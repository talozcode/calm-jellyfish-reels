"""Refill the Stories bank from recent POSTED Reels (31/12/2026, Tal: "why there are no new stories?": the bank ran out after story-359 on 30/12).
Cuts 15 s from each recent posted Reel master on the Mac (sound kept, so each Story has its Reel's own track), numbers them after the highest existing
story-NNN, uploads them to the 'reels' release and appends them to stories.json (colours shuffled). Files kept in media/2026-12-31-stories-refill.
usage: python3 story_refill.py [N=40] [DRY=1]"""
import json, os, random, subprocess, sys, re
here = os.path.dirname(os.path.abspath(__file__)); os.chdir(here)
N = int(sys.argv[1]) if len(sys.argv) > 1 else 40
MEDIA = os.path.expanduser('~/Projects/jellyfish-aquarium/media'); OUT = MEDIA + '/2026-12-31-stories-refill'; os.makedirs(OUT, exist_ok=True)
items = json.load(open('stories.json')); used_from = ' '.join(s['from'] for s in items)
top = max(int(re.search(r'(\d+)', s['file']).group(1)) for s in items)
posted = json.load(open('posted.json'))
found = subprocess.run(['find', MEDIA, '-name', '*.mp4', '-not', '-path', '*/raw/*', '-not', '-path', '*/DELETED*'], capture_output=True, text=True).stdout.split('\n')
where = {}
for p in found:
    where.setdefault(os.path.basename(p), p)
cands = []
for x in reversed(posted):
    f = x['file']
    if f in where and f[:-4] not in used_from and not f.startswith(('snow', 'xmas', 'reel-', 'couple-')): cands.append((f, where[f]))
    if len(cands) >= N * 2: break
random.seed(31); random.shuffle(cands); cands = cands[:N]
new = []
for i, (f, src) in enumerate(cands, top + 1):
    name = f'story-{i:03d}.mp4'; out = OUT + '/' + name
    d = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', src], capture_output=True, text=True).stdout or 0)
    ss = 2 if d >= 18 else 1
    subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-ss', str(ss), '-t', '15', '-i', src, '-vf', 'scale=1080:1920:flags=lanczos',
        '-af', 'afade=t=in:st=0:d=0.6,afade=t=out:st=13.5:d=1.5', '-c:v', 'libx264', '-profile:v', 'high', '-preset', 'medium', '-crf', '20',
        '-maxrate', '12M', '-bufsize', '24M', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', out], check=True)
    new.append({'file': name, 'kind': 'video', 'from': f'{f} at {ss} to {ss + 15} s (posted Reel)'}); print(name, '<-', f, flush=True)
if os.environ.get('DRY') == '1': sys.exit(0)
src = open('release.py').read().split("queue, posted =")[0]; exec(src)   # api(), release(), REPO
r = release()
for s in new:
    api('POST', f"https://uploads.github.com/repos/{REPO}/releases/{r['id']}/assets?name={s['file']}", open(OUT + '/' + s['file'], 'rb').read(), 'video/mp4'); print('uploaded', s['file'], flush=True)
json.dump(items + new, open('stories.json', 'w'), indent=1)
open(OUT + '/INDEX.md', 'w').write('# Stories refill 31/12/2026\nMade by calm-jellyfish-reels/story_refill.py from recent posted Reels (15 s each, own sound).\n\n' + ''.join(f"- {s['file']}: {s['from']}\n" for s in new))
