"""Make Instagram stories and put them on the GitHub release (Tal 29/11/2026: "stories every 4 hours").
First the 8 wallpapers (cropped to 1080x1920, so Tal can save them as a "Wallpapers" highlight), then 15 s clips cut from
the 1 minute reel masters (seconds 30 to 45, not the stretch the reel opens with), no text.
Files go to ~/Projects/jellyfish-aquarium/media/2026-11-29-stories/ (kept), stories.json lists the order.
usage (Mac): python3 make_stories.py        then story.py posts the next one (GitHub, every 4 hours)
Needs ffmpeg and the talozcode token (GITHUB_PAT_TALOZCODE)."""
import json, os, subprocess, sys
here = os.path.dirname(os.path.abspath(__file__)); sys.argv = sys.argv[:1]
MEDIA = os.path.expanduser('~/Projects/jellyfish-aquarium/media')
OUT = os.path.join(MEDIA, '2026-11-29-stories'); os.makedirs(OUT, exist_ok=True)
src = open(os.path.join(here, 'release.py')).read().split("queue, posted =")[0]; exec(src)   # api(), release(), REPO, TOKEN

items = []
for i in []:   # wallpapers off (Tal 11/12/2026: stories are videos only; old range(1, 9)): scale to 1080 wide, keep the middle 1920 rows
    f = f'story-{i:03d}.jpg'; out = os.path.join(OUT, f)
    if not os.path.exists(out):
        subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', os.path.join(MEDIA, '2026-11-28-wallpapers', f'calm-jellyfish-wallpaper-0{i}-v2.jpg'),
                        '-vf', 'scale=1080:-2,crop=1080:1920', '-q:v', '2', out], check=True)
    items.append({'file': f, 'kind': 'image', 'from': f'wallpaper 0{i}'})
for k, n in enumerate(list(range(31, 81)) + list(range(81, 141)), 9):   # clips from the 1 minute masters (81 to 140 added 11/12/2026 when the 58 stories ran out)
    master = os.path.join(MEDIA, '2026-11-28-reels-60s', f'reel-{n:03d}.mp4')
    if not os.path.exists(master): continue
    f = f'story-{k:03d}.mp4'; out = os.path.join(OUT, f)
    if not os.path.exists(out):
        subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-ss', '30', '-t', '15', '-i', master,
            '-af', 'afade=t=in:st=0:d=0.6,afade=t=out:st=13.5:d=1.5', '-c:v', 'libx264', '-profile:v', 'high', '-preset', 'medium', '-crf', '20',
            '-maxrate', '12M', '-bufsize', '24M', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', out], check=True)
    items.append({'file': f, 'kind': 'video', 'from': f'reel-{n:03d} at 30 to 45 s'})

# One-colour stories (Tal 16/12/2026: "all of our stories are colorful jellyfish. we need some one color as well"):
# blue, violet, pink, green and amber masters, every other story among those not posted yet.
mono = []
for k, n in enumerate([254, 252, 255, 276, 251, 258, 253, 256, 284, 260, 264, 270, 286, 291, 262], 201):
    master = os.path.join(MEDIA, '2026-11-28-reels-60s', f'reel-{n:03d}.mp4')
    f = f'story-{k:03d}.mp4'; out = os.path.join(OUT, f)
    if not os.path.exists(out):
        subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-ss', '30', '-t', '15', '-i', master,
            '-af', 'afade=t=in:st=0:d=0.6,afade=t=out:st=13.5:d=1.5', '-c:v', 'libx264', '-profile:v', 'high', '-preset', 'medium', '-crf', '20',
            '-maxrate', '12M', '-bufsize', '24M', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', out], check=True)
    mono.append({'file': f, 'kind': 'video', 'from': f'reel-{n:03d} at 30 to 45 s, one colour'})
# One-colour clips RECORDED for Stories (Tal 22/12/2026: "for some reason stories are only colorful jellyfish, why?"). The 15 above ran out on
# 21/12 and the rest of the bank was the natural-colour minute masters. reels/make_story_clips.py in the aquarium project records 15 s clips in
# blue, violet, amber, pink and green in turn; only the ones in ok.json (each looked at on a contact sheet) are used.
OUT2 = os.path.join(MEDIA, '2026-12-22-stories-one-colour'); WHERE = {}
if os.path.exists(os.path.join(OUT2, 'ok.json')):
    bank2 = json.load(open(os.path.join(OUT2, 'bank.json')))
    for name in json.load(open(os.path.join(OUT2, 'ok.json'))):
        f = name + '.mp4'; WHERE[f] = OUT2
        mono.append({'file': f, 'kind': 'video', 'from': f"recorded for Stories, one colour: {bank2[name]['colour']}, {bank2[name]['count']} jellyfish"})
posted = {s['file'] for s in json.load(open(os.path.join(here, 'storied.json')))}
left = [s for s in items if s['file'] not in posted]; mleft = [s for s in mono if s['file'] not in posted]
mixed = []; li = 0   # three one-colour Stories, then one in natural colours (was one and one)
for i, s in enumerate(mleft):
    mixed.append(s)
    if i % 3 == 2 and li < len(left): mixed.append(left[li]); li += 1
mixed += left[li:]
items = [s for s in items + mono if s['file'] in posted] + mixed

old = {s['file'] for s in json.load(open(os.path.join(here, 'stories.json')))} if os.path.exists(os.path.join(here, 'stories.json')) else set()
json.dump(items, open(os.path.join(here, 'stories.json'), 'w'), indent=1)
done = {s['file'] for s in json.load(open(os.path.join(here, 'storied.json')))} if os.path.exists(os.path.join(here, 'storied.json')) else set()
r = release(); have = {a['name'] for a in r['assets']}
for s in items:
    if s['file'] in have or s['file'] in done: continue
    ctype = 'image/jpeg' if s['kind'] == 'image' else 'video/mp4'
    api('POST', f"https://uploads.github.com/repos/{REPO}/releases/{r['id']}/assets?name={s['file']}", open(os.path.join(WHERE.get(s['file'], OUT), s['file']), 'rb').read(), ctype)
    print('uploaded', s['file'], s['from'], flush=True)
with open(os.path.join(OUT, 'INDEX.md'), 'w') as fh:
    fh.write('# Instagram stories (Tal 29/11/2026: "stories every 4 hours")\nMade by ~/Projects/calm-jellyfish-reels/make_stories.py. '
             'Posted in this order by story.py; the copy on the GitHub release is removed once posted, these stay.\n\n')
    for s in items: fh.write(f"- {s['file']}: {s['from']}\n")
