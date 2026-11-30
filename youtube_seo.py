"""Apply the approved SEO (Tal 29/11/2026 "SEO ok", wording in yt_seo.json) to the channel and to the videos already up.
- channel: description (English + 8 languages)
- playlists: creates the three in yt_playlists.json if missing
- every video in yt_posted.json: title, description, tags, translations, and its playlist
Run on the Mac with the vault env: python3 youtube_seo.py"""
import json, os, urllib.request, urllib.parse, urllib.error
here = os.path.dirname(os.path.abspath(__file__))
load = lambda f, d: json.load(open(os.path.join(here, f))) if os.path.exists(os.path.join(here, f)) else d
seo, caps, queue, ytlog = load('yt_seo.json', {}), load('captions.json', {}), load('queue.json', []), load('yt_posted.json', [])
tok = json.load(urllib.request.urlopen(urllib.request.Request('https://oauth2.googleapis.com/token', data=urllib.parse.urlencode({
    'client_id': os.environ['YT_CLIENT_ID'], 'client_secret': os.environ['YT_CLIENT_SECRET'], 'refresh_token': os.environ['YT_REFRESH_TOKEN'],
    'grant_type': 'refresh_token'}).encode())))['access_token']
A = {'Authorization': 'Bearer ' + tok, 'Content-Type': 'application/json'}
def api(method, path, body=None):
    try: return json.load(urllib.request.urlopen(urllib.request.Request('https://www.googleapis.com/youtube/v3/' + path,
                          data=None if body is None else json.dumps(body).encode(), method=method, headers=A), timeout=60))
    except urllib.error.HTTPError as e: raise SystemExit(f'{method} {path.split("?")[0]} -> {e.code} {e.read().decode()[:500]}')

# channel description and its translations
ch = api('GET', 'channels?part=brandingSettings,localizations&mine=true')['items'][0]
b = ch['brandingSettings']; b['channel']['description'] = seo['channel_description']; b['channel']['defaultLanguage'] = 'en'
api('PUT', 'channels?part=brandingSettings', {'id': ch['id'], 'brandingSettings': b})
api('PUT', 'channels?part=localizations', {'id': ch['id'], 'localizations': {l: {'title': 'Calm Jellyfish', 'description': v['channel_description']} for l, v in seo['langs'].items()}})
print('channel description + 8 languages')

# playlists
pls = load('yt_playlists.json', {})
for key, (name, about) in seo['playlists'].items():
    if key not in pls:
        r = api('POST', 'playlists?part=snippet,status', {'snippet': {'title': name, 'description': about, 'defaultLanguage': 'en'}, 'status': {'privacyStatus': 'public'}})
        pls[key] = r['id']; print('playlist', name, r['id'])
json.dump(pls, open(os.path.join(here, 'yt_playlists.json'), 'w'), indent=1)

# videos already up (their descriptions also link the newest public long video, as new Shorts do)
import calendar, time
def latest_long():
    best = None
    for e in load('yt_long.json', []):
        if e.get('withdrawn'): continue   # 30/11: private again
        pa = e.get('publish_at') or e.get('at', '').replace(' UTC', ':00Z').replace(' ', 'T')
        try: t = calendar.timegm(time.strptime(pa[:19], '%Y-%m-%dT%H:%M:%S'))
        except Exception: continue
        if t <= time.time() and (best is None or t > best[0]): best = (t, e['url'])
    return best[1] if best else None
LONG = latest_long()
withlong = lambda d: d.replace('\n\nSubscribe to', f'\n\nWatch the full hour: {LONG}\n\nSubscribe to', 1) if LONG else d
couple_order = [x['file'] for x in queue if x['file'].startswith('couple-')]
for k, e in enumerate(ytlog):
    if e['file'] in couple_order:
        line = caps['couple_lines'][couple_order.index(e['file']) % len(caps['couple_lines'])]
        title, desc, key = f"{line} {seo['couple_suffix']} #shorts", seo['couple_description'], 'couple'
        loc = {l: {'title': f"{line} {v['couple_suffix']} #shorts"[:100], 'description': v['short_description']} for l, v in seo['langs'].items()}
    else:
        i = k % len(seo['short_titles']); title, desc, key = seo['short_titles'][i] + ' #shorts', seo['short_description'], 'shorts'
        loc = {l: {'title': (v['short_titles'][i] + ' #shorts')[:100], 'description': v['short_description']} for l, v in seo['langs'].items()}
    api('PUT', 'videos?part=snippet,localizations', {'id': e['id'], 'snippet': {'title': title[:100], 'description': withlong(desc), 'tags': seo['tags'],
        'categoryId': '15', 'defaultLanguage': 'en'}, 'localizations': loc})
    have = api('GET', f"playlistItems?part=snippet&playlistId={pls[key]}&maxResults=50")
    if e['id'] not in {it['snippet']['resourceId']['videoId'] for it in have.get('items', [])}:
        api('POST', 'playlistItems?part=snippet', {'snippet': {'playlistId': pls[key], 'resourceId': {'kind': 'youtube#video', 'videoId': e['id']}}})
    e['title'] = title[:100]; print('video', e['id'], '|', title[:100])
json.dump(ytlog, open(os.path.join(here, 'yt_posted.json'), 'w'), indent=1)
