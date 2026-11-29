"""Upload a long video to YouTube @calm_jellyfish (runs on GitHub, long.yml). The Mac records it in real time; GitHub joins the parts,
upscales to 1440p (YouTube then streams it at a much higher bitrate) and calls this. Wording: yt_seo.json long_* (Tal: "SEO ok").
Env: YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN, VIDEO, THUMB, HOURS ("1 Hour"), LENGTH ("one hour"), PRIVACY. Log: yt_long.json."""
import json, os, time, urllib.request, urllib.parse, urllib.error
here = os.path.dirname(os.path.abspath(__file__))
load = lambda f, d: json.load(open(os.path.join(here, f))) if os.path.exists(os.path.join(here, f)) else d
seo, log, pls = load('yt_seo.json', {}), load('yt_long.json', []), load('yt_playlists.json', {})
HOURS, LENGTH = os.environ.get('HOURS', '1 Hour'), os.environ.get('LENGTH', 'one hour')
def fit(t):   # keep titles within YouTube's 100 characters by dropping the "screensaver" part first
    if len(t) <= 100: return t
    parts = t.split(' • ')
    return ' • '.join(parts[:1] + parts[2:])[:100] if len(parts) == 3 else t[:100]
VARIANT = int(os.environ.get('VARIANT', '0') or 0)
variants = seo.get('long_title_variants') or [seo['long_title']]
title = fit(variants[VARIANT % len(variants)].format(hours=HOURS))   # rotating English titles; translations use the main one
desc = seo['long_description'].format(length=LENGTH)
loc = {l: {'title': fit(v['long_title'].format(hours=v['hours'].get(HOURS, HOURS))), 'description': v['long_description'].format(length=v['lengths'].get(LENGTH, LENGTH))}
       for l, v in seo['langs'].items() if 'long_title' in v}
tok = json.load(urllib.request.urlopen(urllib.request.Request('https://oauth2.googleapis.com/token', data=urllib.parse.urlencode({
    'client_id': os.environ['YT_CLIENT_ID'], 'client_secret': os.environ['YT_CLIENT_SECRET'], 'refresh_token': os.environ['YT_REFRESH_TOKEN'],
    'grant_type': 'refresh_token'}).encode())))['access_token']
A = {'Authorization': 'Bearer ' + tok}
path = os.environ['VIDEO']; size = os.path.getsize(path)
meta = {'snippet': {'title': title, 'description': desc, 'tags': seo['long_tags'], 'categoryId': '15', 'defaultLanguage': 'en'},
        'localizations': loc, 'status': {'privacyStatus': os.environ.get('PRIVACY', 'public'), 'selfDeclaredMadeForKids': False, 'embeddable': True}}
if os.environ.get('PUBLISH_AT'):   # publish later at this time (YouTube needs the video private until then)
    meta['status']['privacyStatus'] = 'private'; meta['status']['publishAt'] = os.environ['PUBLISH_AT']
r = urllib.request.urlopen(urllib.request.Request('https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status,localizations',
    data=json.dumps(meta).encode(), headers={**A, 'Content-Type': 'application/json; charset=UTF-8', 'X-Upload-Content-Length': str(size),
    'X-Upload-Content-Type': 'video/mp4'}), timeout=60)
session = r.headers['Location']; CH = 64 * 1024 * 1024; pos = 0; v = None
with open(path, 'rb') as f:
    while pos < size:
        f.seek(pos); data = f.read(CH); end = pos + len(data) - 1
        for attempt in range(6):
            try:
                resp = urllib.request.urlopen(urllib.request.Request(session, data=data, method='PUT', headers={
                    'Content-Range': f'bytes {pos}-{end}/{size}', 'Content-Type': 'video/mp4'}), timeout=600)
                v = json.load(resp); pos = size; break
            except urllib.error.HTTPError as e:
                if e.code == 308:   # chunk received; continue from where YouTube says it is
                    rng = e.headers.get('Range'); pos = int(rng.split('-')[1]) + 1 if rng else pos; break
                if e.code >= 500: time.sleep(10 * (attempt + 1)); continue
                raise SystemExit(f'upload failed {e.code} {e.read().decode()[:400]}')
            except Exception as e: print('retry', e); time.sleep(10 * (attempt + 1))
        else: raise SystemExit('upload kept failing')
        print(f'{pos // 1048576} / {size // 1048576} MB', flush=True)
vid = v['id']; print('uploaded', vid, title)
if os.environ.get('THUMB') and os.path.exists(os.environ['THUMB']):
    try:
        urllib.request.urlopen(urllib.request.Request(f'https://www.googleapis.com/upload/youtube/v3/thumbnails/set?videoId={vid}', data=open(os.environ['THUMB'], 'rb').read(),
            headers={**A, 'Content-Type': 'image/jpeg'}), timeout=120); print('thumbnail set')
    except urllib.error.HTTPError as e: print('thumbnail not set (needs a phone-verified channel?)', e.code, e.read().decode()[:200])
if pls.get('long'):
    try:
        urllib.request.urlopen(urllib.request.Request('https://www.googleapis.com/youtube/v3/playlistItems?part=snippet', data=json.dumps(
            {'snippet': {'playlistId': pls['long'], 'resourceId': {'kind': 'youtube#video', 'videoId': vid}}}).encode(), headers={**A, 'Content-Type': 'application/json'}), timeout=60)
        print('added to playlist long')
    except urllib.error.HTTPError as e: print('playlist add failed', e.code)
if not os.environ.get('PUBLISH_AT'):   # the newest public long video is the channel trailer for new visitors
    try:
        ch = json.load(urllib.request.urlopen(urllib.request.Request('https://www.googleapis.com/youtube/v3/channels?part=brandingSettings&mine=true', headers=A)))['items'][0]
        b = ch['brandingSettings']; b.setdefault('channel', {})['unsubscribedTrailer'] = vid
        urllib.request.urlopen(urllib.request.Request('https://www.googleapis.com/youtube/v3/channels?part=brandingSettings', method='PUT',
            data=json.dumps({'id': ch['id'], 'brandingSettings': b}).encode(), headers={**A, 'Content-Type': 'application/json'})); print('channel trailer set')
    except urllib.error.HTTPError as e: print('trailer not set', e.code, e.read().decode()[:200])
log.append({'id': vid, 'url': f'https://youtube.com/watch?v={vid}', 'title': title, 'at': time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime()),
            'release': os.environ.get('TAG', ''), 'hours': HOURS, 'publish_at': os.environ.get('PUBLISH_AT', '')})
json.dump(log, open(os.path.join(here, 'yt_long.json'), 'w'), indent=1, ensure_ascii=False)
