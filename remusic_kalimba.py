"""Tal 27/12/2026: "C · Kalimba Garden add it" ... "do the reels tracks". Gives one in three WAITING Reels (tank, line and tint Reels; cuts and kaleido keep
their own music) a Kalimba Garden track of its own from media/2026-12-27-kalimba-tracks/kNN.m4a (18 tracks: own key, own tune). Picture untouched (the
release copy, with its burned-in line, is the source); only the sound changes. The release copy before the change is kept in
media/2026-12-27-kalimba-reels/before/, the new file in media/2026-12-27-kalimba-reels/, both under the Reel's own name; the release gets the new one.
usage: python3 remusic_kalimba.py [DRY=1]"""
import json, os, subprocess, sys, urllib.request
here = os.path.dirname(os.path.abspath(__file__)); os.chdir(here)
M = os.path.expanduser('~/Projects/jellyfish-aquarium/media'); T = M + '/2026-12-27-kalimba-tracks'; OUT = M + '/2026-12-27-kalimba-reels'
os.makedirs(OUT + '/before', exist_ok=True)
REPO = 'talozcode/calm-jellyfish-reels'; REL = f'https://github.com/{REPO}/releases/download/reels/'
posted = {p['file'] for p in json.load(open('posted.json'))}
waiting = [q for q in json.load(open('queue.json')) if q['file'] not in posted and not q.get('hold') and not q.get('on') and q.get('fmt') in ('tank', 'line', 'tint')]
used = json.load(open(OUT + '/tracks.json')) if os.path.exists(OUT + '/tracks.json') else {}
pick = [q['file'] for i, q in enumerate(waiting) if i % 3 == 1]
tracks = sorted(f for f in os.listdir(T) if f.startswith('k') and f.endswith('.m4a'))
for f in pick:
    if f in used: continue
    before = OUT + '/before/' + f
    if not os.path.exists(before):
        try: urllib.request.urlretrieve(REL + f, before)
        except Exception as e: print('not on the release yet, skipped:', f, e); continue
    dur = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', before], capture_output=True, text=True).stdout)
    tr = tracks[len(used) % len(tracks)]
    subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', before, '-stream_loop', '-1', '-i', T + '/' + tr, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-t', f'{dur:.3f}',
                    '-af', f'afade=t=in:st=0:d=0.3,afade=t=out:st={max(0, dur - 1.5):.2f}:d=1.5', '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-movflags', '+faststart', OUT + '/' + f], check=True)
    used[f] = tr; print(f, '<-', tr, f'{dur:.1f} s', flush=True)
json.dump(used, open(OUT + '/tracks.json', 'w'), indent=1)
open(OUT + '/INDEX.md', 'w').write('# 2026-12-27 Reels with Kalimba Garden music (Tal: "do the reels tracks")\n'
    'One in three waiting tank/line/tint Reels: picture unchanged (the release copy), sound = a Kalimba Garden track from ../2026-12-27-kalimba-tracks.\n'
    'tracks.json = which track each Reel has. before/ = the release copy before the change (same name). Made by calm-jellyfish-reels/remusic_kalimba.py.\n')
if os.environ.get('DRY') == '1': sys.exit(0)
tok = open(os.path.expanduser('~/.config/claude-vault/reference_talozcode_github_pat.env')).read()
tok = [l.split('=', 1)[1].strip().strip('"\'') for l in tok.splitlines() if 'GITHUB_PAT_TALOZCODE' in l or l.startswith('GH_TOKEN')][0]
def api(method, url, data=None, ctype='application/json'):
    rq = urllib.request.Request(url, data=data, method=method, headers={'Authorization': 'Bearer ' + tok, 'Content-Type': ctype, 'Accept': 'application/vnd.github+json'})
    return json.load(urllib.request.urlopen(rq, timeout=300)) if method != 'DELETE' else urllib.request.urlopen(rq, timeout=60).status
rel = api('GET', f'https://api.github.com/repos/{REPO}/releases/tags/reels'); assets = {}; page = 1
while True:
    a = api('GET', f'https://api.github.com/repos/{REPO}/releases/{rel["id"]}/assets?per_page=100&page={page}')
    if not a: break
    assets.update({x['name']: x['id'] for x in a}); page += 1
done = json.load(open(OUT + '/uploaded.json')) if os.path.exists(OUT + '/uploaded.json') else []
for f in used:
    if f in done or f in posted: continue
    if f in assets: api('DELETE', f'https://api.github.com/repos/{REPO}/releases/assets/{assets[f]}')
    api('POST', f'https://uploads.github.com/repos/{REPO}/releases/{rel["id"]}/assets?name={f}', open(OUT + '/' + f, 'rb').read(), 'video/mp4')
    done.append(f); json.dump(done, open(OUT + '/uploaded.json', 'w'), indent=1); print('replaced', f, flush=True)
