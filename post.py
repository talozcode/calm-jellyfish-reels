"""Post the next reel from the bank to Instagram @calm_jellyfish (runs daily on GitHub Actions).
Upload is direct (resumable upload to rupload.facebook.com), so the videos never need public hosting.
Env: IG_ACCESS_TOKEN, IG_USER_ID (repo secrets). DRY_RUN=1 does everything except the final publish.
Files: queue.json (order, cover frame), captions.json (approved wording), posted.json (log, committed back by the workflow)."""
import json, os, subprocess, sys, time, urllib.request, urllib.parse, urllib.error
API = 'https://graph.facebook.com/v24.0'
T, U = os.environ['IG_ACCESS_TOKEN'], os.environ['IG_USER_ID']
DRY = os.environ.get('DRY_RUN') == '1'
here = os.path.dirname(os.path.abspath(__file__))
load = lambda f, d: json.load(open(os.path.join(here, f))) if os.path.exists(os.path.join(here, f)) else d

def call(method, url, data=None, headers=None, body=None):
    if data is not None: body = urllib.parse.urlencode(data).encode()
    req = urllib.request.Request(url, data=body, method=method, headers=headers or {})
    try: return json.load(urllib.request.urlopen(req, timeout=300))
    except urllib.error.HTTPError as e: raise SystemExit(f'{method} {url.split("?")[0]} -> {e.code} {e.read().decode()[:500]}')

queue, caps, posted = load('queue.json', []), load('captions.json', {}), load('posted.json', [])
if str(caps.get('status', '')).startswith('DRAFT') and not DRY:
    print('Captions are still a draft (waiting for Tal). Nothing posted.'); sys.exit(0)
# never two posts too close together (the Mac and GitHub can both post; Tal's extra runs pass MIN_GAP_HOURS=2)
gap = float(os.environ.get('MIN_GAP_HOURS', '12'))
if posted and not DRY:
    import calendar; last = calendar.timegm(time.strptime(posted[-1]['at'], '%Y-%m-%d %H:%M UTC'))
    if time.time() - last < gap * 3600:
        print(f"Last post was at {posted[-1]['at']}, under {gap:g} h ago. Nothing posted."); open(os.path.join(here, '.skipped'), 'w').write('1'); sys.exit(0)
done = {p['file'] for p in posted}
todo = [q for q in queue if q['file'] not in done]
if not todo: raise SystemExit('Reel bank is empty: render a new batch (see README).')
q = todo[0]; n = len(posted)

# caption: searchable first line (rotates within the reel's kind), the site line, up to 5 hashtags (rotating sets)
lines = caps['first_lines'][q['kind']]
first = lines[(n // 2) % len(lines)] if q['kind'] == 'closeup' else lines[n % len(lines)]
tags = caps['hashtag_sets'][n % len(caps['hashtag_sets'])]
assert len(tags) <= 5
caption = f"{first}\n\n{caps['site_line']}\n\n" + ' '.join('#' + t for t in tags)

path = os.path.join(here, 'reels', q['file'])
# on-screen line over the first seconds (Tal 28/11/2026), rotating; the 15 s launch reels had none
overlay = None
if caps.get('overlays') and q['file'] >= 'reel-031.mp4':
    k = sum(1 for p in posted if p.get('overlay')) % len(caps['overlays'])
    png = os.path.join(here, 'overlays', f'{k + 1:02d}.png'); overlay = caps['overlays'][k]
    os.makedirs(os.path.join(here, '.work'), exist_ok=True); out = os.path.join(here, '.work', q['file'])
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', path, '-framerate', '30', '-loop', '1', '-t', '6', '-i', png, '-filter_complex',
        '[1:v]format=rgba,fade=t=in:st=0.3:d=0.8:alpha=1,fade=t=out:st=4.2:d=0.9:alpha=1[o];[0:v][o]overlay=0:0:eof_action=pass,format=yuv420p[v]',
        '-map', '[v]', '-map', '0:a', '-c:v', 'libx264', '-profile:v', 'high', '-preset', 'medium', '-crf', '20', '-maxrate', '12M', '-bufsize', '24M',
        '-c:a', 'copy', '-movflags', '+faststart', out], check=True)
    path = out; print('overlay', k + 1, overlay)
size = os.path.getsize(path)
c = call('POST', f'{API}/{U}/media', {'media_type': 'REELS', 'upload_type': 'resumable', 'caption': caption,
         'share_to_feed': 'true', 'thumb_offset': str(q.get('thumb_offset', 0)), 'audio_name': caps['audio_name'],
         'access_token': T})
cid = c['id']; print('container', cid, q['file'], size // 1024, 'KB')
up = call('POST', f'https://rupload.facebook.com/ig-api-upload/v24.0/{cid}', body=open(path, 'rb').read(),
          headers={'Authorization': f'OAuth {T}', 'offset': '0', 'file_size': str(size), 'Content-Type': 'application/octet-stream'})
print('upload', up)
for i in range(60):
    st = call('GET', f'{API}/{cid}?' + urllib.parse.urlencode({'fields': 'status_code,status', 'access_token': T}))
    if st.get('status_code') == 'FINISHED': break
    if st.get('status_code') in ('ERROR', 'EXPIRED'): raise SystemExit(f'processing failed: {st}')
    time.sleep(10)
else: raise SystemExit(f'processing timed out: {st}')
print('processed'); print('caption:\n' + caption)
if DRY: print('DRY_RUN: not published'); sys.exit(0)
pub = call('POST', f'{API}/{U}/media_publish', {'creation_id': cid, 'access_token': T})
link = call('GET', f"{API}/{pub['id']}?" + urllib.parse.urlencode({'fields': 'permalink', 'access_token': T})).get('permalink')
posted.append({'file': q['file'], 'media_id': pub['id'], 'permalink': link, 'at': time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime()), 'caption': caption, 'overlay': overlay})
json.dump(posted, open(os.path.join(here, 'posted.json'), 'w'), indent=1)
left = len(todo) - 1
print('published', link, '|', left, 'reels left')
open(os.path.join(here, '.left'), 'w').write(str(left))
