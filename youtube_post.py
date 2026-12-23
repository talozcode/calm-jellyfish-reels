"""Post a reel to YouTube @calm_jellyfish as a Short (Tal 29/11/2026: "same concept as instagram", Shorts about 3 a day).
Runs inside the Instagram post workflow, right after a reel is posted there and before it is removed from the release:
the same file goes to YouTube with every Reel that was posted (no hour test since 23/12/2026; '.skipped' means Instagram posted nothing).
Env: YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN (repo secrets). FILE=reel-xxx.mp4 posts that file (any hour).
PRIVACY=public|unlisted|private (default public). LOCAL=<path> uploads a file from disk. Log: yt_posted.json (committed by the workflow).
Wording: the title is the reel's Instagram first line (approved by Tal); the description swaps the Instagram-only phrases."""
import json, os, sys, time, urllib.request, urllib.parse, urllib.error
here = os.path.dirname(os.path.abspath(__file__))
load = lambda f, d: json.load(open(os.path.join(here, f))) if os.path.exists(os.path.join(here, f)) else d
REPO = os.environ.get('REPO', 'talozcode/calm-jellyfish-reels')
posted, ytlog, caps = load('posted.json', []), load('yt_posted.json', []), load('captions.json', {})

FILE = os.environ.get('FILE')
if not FILE:
    if os.path.exists(os.path.join(here, '.skipped')): print('Instagram skipped this slot; nothing for YouTube.'); sys.exit(0)
    # 23/12/2026: the hour test is gone. It dated from 6 Reels and 3 Shorts a day; since 19/12 every Reel has a Short, and post.py posts one Reel
    # per slot. With the test, a Reel that went out late (the backup run, or a start by hand) got NO Short: tank-618 (22/12) and tank-525 (23/12).
    if not posted: sys.exit(0)
    FILE = posted[-1]['file']
if FILE in {y['file'] for y in ytlog}: print(FILE, 'is already on YouTube.'); sys.exit(0)

# SEO wording (Tal 29/11/2026 "SEO ok"): yt_seo.json. Titles rotate, keyword first; couple reels keep their line.
seo = load('yt_seo.json', {})
queue = load('queue.json', [])
couple_order = [x['file'] for x in queue if x['file'].startswith('couple-')]
k = len(ytlog)
if FILE in couple_order:
    line = caps['couple_lines'][couple_order.index(FILE) % len(caps['couple_lines'])]
    title = f"{line} {seo['couple_suffix']} #shorts"; desc = seo['couple_description']
    loc = {l: {'title': f"{line} {v['couple_suffix']} #shorts"[:100], 'description': v['short_description']} for l, v in seo['langs'].items()}
    playlist = 'couple'
else:
    i = k % len(seo['short_titles'])
    title = seo['short_titles'][i] + ' #shorts'; desc = seo['short_description']
    loc = {l: {'title': (v['short_titles'][i] + ' #shorts')[:100], 'description': v['short_description']} for l, v in seo['langs'].items()}
    playlist = 'shorts'
title = title[:100]
# Shorts lead to the long videos (what grows a channel like this): link the newest long video that is already public
def latest_long():
    import calendar
    best = None
    for e in load('yt_long.json', []):
        if e.get('withdrawn'): continue   # 30/11: private again
        pa = e.get('publish_at') or e.get('at', '').replace(' UTC', ':00Z').replace(' ', 'T')
        try: t = calendar.timegm(time.strptime(pa[:19], '%Y-%m-%dT%H:%M:%S'))
        except Exception: continue
        if t <= time.time() and (best is None or t > best[0]): best = (t, e['url'])
    return best[1] if best else None
LONG = latest_long()
if LONG:
    desc = desc.replace('\n\nSubscribe to', f'\n\nWatch the full hour: {LONG}\n\nSubscribe to', 1)

def form(url, data):
    return json.load(urllib.request.urlopen(urllib.request.Request(url, data=urllib.parse.urlencode(data).encode()), timeout=60))
tok = form('https://oauth2.googleapis.com/token', {'client_id': os.environ['YT_CLIENT_ID'], 'client_secret': os.environ['YT_CLIENT_SECRET'],
           'refresh_token': os.environ['YT_REFRESH_TOKEN'], 'grant_type': 'refresh_token'})['access_token']
A = {'Authorization': 'Bearer ' + tok}

video = open(os.environ['LOCAL'], 'rb').read() if os.environ.get('LOCAL') else urllib.request.urlopen(f'https://github.com/{REPO}/releases/download/reels/{FILE}', timeout=300).read()
# Tal 29/11/2026 "can quality be better?": YouTube gives 1440p uploads a much better stream (test: 1440p VP9 4.7 Mbps vs 1080p
# about 1.3 to 1.9 Mbps for the same reel), so upscale to 1440x2560 before upload. UPSCALE=0 uploads the file as it is.
if os.environ.get('UPSCALE', '1') != '0':
    import subprocess, tempfile
    d = tempfile.mkdtemp(); src, dst = os.path.join(d, 'in.mp4'), os.path.join(d, 'out.mp4'); open(src, 'wb').write(video)
    subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', src, '-vf', 'scale=1440:2560:flags=lanczos,format=yuv420p', '-c:v', 'libx264',
                    '-profile:v', 'high', '-preset', 'medium', '-crf', '15', '-c:a', 'copy', '-movflags', '+faststart', dst], check=True)
    video = open(dst, 'rb').read(); print('upscaled to 1440x2560,', round(len(video) / 1e6), 'MB')
meta = {'snippet': {'title': title, 'description': desc, 'tags': seo['tags'], 'categoryId': '15', 'defaultLanguage': 'en'},
        'localizations': loc,
        'status': {'privacyStatus': os.environ.get('PRIVACY', 'public'), 'selfDeclaredMadeForKids': False, 'embeddable': True}}
try:
    r = urllib.request.urlopen(urllib.request.Request('https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status,localizations',
        data=json.dumps(meta).encode(), headers={**A, 'Content-Type': 'application/json; charset=UTF-8',
        'X-Upload-Content-Length': str(len(video)), 'X-Upload-Content-Type': 'video/mp4'}), timeout=60)
    session = r.headers['Location']
    v = json.load(urllib.request.urlopen(urllib.request.Request(session, data=video, method='PUT', headers={'Content-Type': 'video/mp4'}), timeout=900))
except urllib.error.HTTPError as e: raise SystemExit(f'YouTube upload failed: {e.code} {e.read().decode()[:600]}')
vid = v['id']
# add it to its playlist (ids in yt_playlists.json, made by youtube_seo.py)
pl = load('yt_playlists.json', {}).get(playlist)
if pl:
    try:
        urllib.request.urlopen(urllib.request.Request('https://www.googleapis.com/youtube/v3/playlistItems?part=snippet', data=json.dumps(
            {'snippet': {'playlistId': pl, 'resourceId': {'kind': 'youtube#video', 'videoId': vid}}}).encode(), headers={**A, 'Content-Type': 'application/json'}), timeout=60)
        print('added to playlist', playlist)
    except urllib.error.HTTPError as e: print('playlist add failed', e.code, e.read().decode()[:200])
# what YouTube actually did with it (a new app's uploads can be held as private until Google reviews the app)
time.sleep(5)
st = json.load(urllib.request.urlopen(urllib.request.Request(f'https://www.googleapis.com/youtube/v3/videos?part=status&id={vid}', headers=A), timeout=60))
privacy = st['items'][0]['status']['privacyStatus'] if st.get('items') else '?'
ytlog.append({'file': FILE, 'id': vid, 'url': f'https://youtube.com/shorts/{vid}', 'at': time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime()),
              'title': title, 'privacy_asked': meta['status']['privacyStatus'], 'privacy_now': privacy})
json.dump(ytlog, open(os.path.join(here, 'yt_posted.json'), 'w'), indent=1)
print('YouTube', ytlog[-1]['url'], 'privacy asked', meta['status']['privacyStatus'], 'now', privacy, '|', title)
