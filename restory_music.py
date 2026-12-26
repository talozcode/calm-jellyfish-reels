"""Tal 26/12/2026: "all stories have the same music!" The Stories carried the page's built-in styles (glow/piano/strings/shore/breath), which are one engine
and sound alike. This gives every WAITING Story its own track from media/2026-12-20-lively-music/v2/tNN.m4a (36 different tracks, 18 s) and replaces its copy on the
release, same file name. Originals stay untouched; the new files are in media/2026-12-26-stories-music/ (make_stories.py uploads from there from now on).
usage: python3 restory_music.py [DRY=1]"""
import json, os, subprocess, sys, urllib.request
here = os.path.dirname(os.path.abspath(__file__)); os.chdir(here)
M = os.path.expanduser('~/Projects/jellyfish-aquarium/media'); T = M + '/2026-12-20-lively-music/v2'; OUT = M + '/2026-12-26-stories-music'; os.makedirs(OUT, exist_ok=True)
SRC = [M + '/2026-12-22-stories-one-colour', M + '/2026-11-29-stories']
posted = {s['file'] for s in json.load(open('storied.json'))}
waiting = [s['file'] for s in json.load(open('stories.json')) if s['file'] not in posted and s['kind'] == 'video']
tracks = sorted(f for f in os.listdir(T) if f.endswith('.m4a'))
used = json.load(open(OUT + '/tracks.json')) if os.path.exists(OUT + '/tracks.json') else {}
for i, f in enumerate(waiting):
    if f in used: continue
    src = next((d + '/' + f for d in SRC if os.path.exists(d + '/' + f)), None)
    if not src: print('no source for', f); continue
    tr = tracks[(len(used)) % len(tracks)]
    subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', src, '-i', T + '/' + tr, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-t', '15',
                    '-af', 'afade=t=in:st=0:d=0.6,afade=t=out:st=13.5:d=1.5', '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-movflags', '+faststart', OUT + '/' + f], check=True)
    used[f] = tr; print(f, '<-', tr, flush=True)
json.dump(used, open(OUT + '/tracks.json', 'w'), indent=1)
open(OUT + '/INDEX.md', 'w').write('# 2026-12-26 Stories with their own music (Tal: "all stories have the same music!")\nEach file = the waiting Story with its video unchanged and a different track '
    'from media/2026-12-20-lively-music/v2. tracks.json = which track each one has. Made by calm-jellyfish-reels/restory_music.py.\n')
if os.environ.get('DRY') == '1': sys.exit(0)
tok = open(os.path.expanduser('~/.config/claude-vault/reference_talozcode_github_pat.env')).read()
tok = [l.split('=', 1)[1].strip().strip('"\'') for l in tok.splitlines() if 'GITHUB_PAT_TALOZCODE' in l or l.startswith('GH_TOKEN')][0]
REPO = 'talozcode/calm-jellyfish-reels'
def api(method, url, data=None, ctype='application/json'):
    rq = urllib.request.Request(url, data=data, method=method, headers={'Authorization': 'Bearer ' + tok, 'Content-Type': ctype, 'Accept': 'application/vnd.github+json'})
    try: return json.load(urllib.request.urlopen(rq, timeout=300)) if method != 'DELETE' else urllib.request.urlopen(rq, timeout=60).status
    except urllib.error.HTTPError as e: print('HTTP', e.code, url[-60:]); raise
rel = api('GET', f'https://api.github.com/repos/{REPO}/releases/tags/reels'); assets = {}
page = 1
while True:
    a = api('GET', f'https://api.github.com/repos/{REPO}/releases/{rel["id"]}/assets?per_page=100&page={page}')
    if not a: break
    assets.update({x['name']: x['id'] for x in a}); page += 1
for f in waiting:
    if f not in used: continue
    if f in assets: api('DELETE', f'https://api.github.com/repos/{REPO}/releases/assets/{assets[f]}')
    api('POST', f'https://uploads.github.com/repos/{REPO}/releases/{rel["id"]}/assets?name={f}', open(OUT + '/' + f, 'rb').read(), 'video/mp4')
    print('replaced', f, flush=True)
