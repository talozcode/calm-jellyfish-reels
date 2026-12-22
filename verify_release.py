"""Are the Reels waiting on the GitHub release whole? (22/12/2026, after tank-694 went out damaged)
For every queued, unposted file on the release: downloads it, counts the frames that decode, compares picture and sound length. Prints each bad one
and a total. Read only (nothing is changed on the release); the downloads go to a temp folder and are removed.
usage (Mac): python3 verify_release.py [first-N]     Needs ffprobe and the talozcode token."""
import json, os, subprocess, sys, tempfile, urllib.request
here = os.path.dirname(os.path.abspath(__file__))
exec(open(os.path.join(here, 'release.py')).read().split("queue, posted =")[0])   # api(), release(), REPO
queue = json.load(open(os.path.join(here, 'queue.json'))); done = {p['file'] for p in json.load(open(os.path.join(here, 'posted.json')))}
todo = [q['file'] for q in queue if q['file'] not in done][:int(sys.argv[1]) if len(sys.argv) > 1 else 9999]
assets = {a['name']: a for a in release()['assets']}; tmp = tempfile.mkdtemp(); bad = []; n = 0
for f in todo:
    a = assets.get(f)
    if not a: print('not on the release:', f, flush=True); continue
    p = os.path.join(tmp, f); urllib.request.urlretrieve(f"https://github.com/{REPO}/releases/download/reels/{f}", p)
    v = json.loads(subprocess.run(['ffprobe', '-v', 'error', '-count_frames', '-select_streams', 'v:0', '-show_entries', 'stream=nb_read_frames,r_frame_rate,duration', '-of', 'json', p], capture_output=True, text=True).stdout or '{}').get('streams', [{}])[0]
    au = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'a:0', '-show_entries', 'stream=duration', '-of', 'csv=p=0', p], capture_output=True, text=True).stdout.strip()
    size = os.path.getsize(p); os.remove(p); n += 1
    try:
        fr = int(v['nb_read_frames']); num, den = v['r_frame_rate'].split('/'); fps = float(num) / float(den); vs = float(v['duration']); a_s = float(au)
        ok = size == a['size'] and fr >= .98 * vs * fps and abs(vs - a_s) < .7
    except Exception: ok = False; fr = vs = a_s = '?'
    if not ok: bad.append(f); print('BAD', f, 'frames', fr, 'picture', vs, 'sound', a_s, 'bytes', size, 'of', a['size'], flush=True)
    elif n % 10 == 0: print(n, 'checked, last', f, fr, 'frames', flush=True)
print(f'{n} checked, {len(bad)} bad' + (': ' + ', '.join(bad) if bad else ''))
