"""Reel videos live as files on the GitHub release "reels", not in the repo (Tal 28/11/2026: no need to keep a video once it is posted).
  python3 release.py upload         Mac: upload every queued, unposted reel that is not on the release yet (from the render folders),
                                    with its on-screen line burned in. Instagram fetches each reel from the release link (direct uploads
                                    over ~10 MB started failing on 28/11/2026; the link works at any size).
  python3 release.py fetch          GitHub: download the next queued reel into reels/
  python3 release.py reburn         Mac: burn the lines again into every queued reel on the release and replace it
  python3 release.py delete-posted  after a post: remove every posted reel from the release
Env: GH_TOKEN (Actions: GITHUB_TOKEN; Mac: the talozcode token), REPO (owner/name, default talozcode/calm-jellyfish-reels).
The master copies stay in the jellyfish project's media folders on the Mac."""
import json, os, subprocess, sys, urllib.request, urllib.error
here = os.path.dirname(os.path.abspath(__file__))
REPO = os.environ.get('REPO', 'talozcode/calm-jellyfish-reels'); TAG = 'reels'
TOKEN = os.environ.get('GH_TOKEN') or os.environ.get('GITHUB_PAT_TALOZCODE')
BANKS = [os.path.expanduser('~/Projects/jellyfish-aquarium/media/' + b) for b in ('2026-12-28-grow-reel', '2026-12-24-xmas-snow', '2026-12-26-cuts-rerecorded', '2026-12-20-tint-reels', '2026-12-20-kaleido-reels', '2026-12-20-cuts-reels-v2', '2026-11-28-reels-60s', '2026-11-28-reels', '2026-11-29-couple-60s', '2026-12-02-hook-reels', '2026-12-14-close-loops', '2026-12-18-orbit-reels', '2026-12-18-orbit-reels-v56', '2026-12-20-tonights-tank', '2026-12-20-cuts-reels')]
def finished(f):
    """The master file, only once make_bank.py has listed it in bank.json (so a reel still encoding is never uploaded)."""
    for b in BANKS:
        bank = json.load(open(os.path.join(b, 'bank.json'))) if os.path.exists(os.path.join(b, 'bank.json')) else {}
        if f[:-4] in bank and os.path.exists(os.path.join(b, f)): return os.path.join(b, f)
load = lambda f, d: json.load(open(os.path.join(here, f))) if os.path.exists(os.path.join(here, f)) else d

def api(method, url, body=None, ctype='application/json'):
    h = {'Authorization': f'Bearer {TOKEN}', 'Accept': 'application/vnd.github+json'}
    if body is not None: h['Content-Type'] = ctype
    req = urllib.request.Request(url if url.startswith('http') else 'https://api.github.com' + url, data=body, method=method, headers=h)
    try:
        with urllib.request.urlopen(req, timeout=600) as r: t = r.read(); return json.loads(t) if t else {}
    except urllib.error.HTTPError as e:
        if e.code == 404 and method == 'GET': return None
        raise SystemExit(f'{method} {url} -> {e.code} {e.read().decode()[:300]}')

def release():
    r = api('GET', f'/repos/{REPO}/releases/tags/{TAG}')
    if r is None: r = api('POST', f'/repos/{REPO}/releases', json.dumps({'tag_name': TAG, 'name': 'Reel bank', 'body': 'Videos waiting to be posted. Each is removed once it is on Instagram.'}).encode())
    r['assets'] = []   # every page: the release holds more than 100 files once stories are on it
    for page in range(1, 20):
        got = api('GET', f"/repos/{REPO}/releases/{r['id']}/assets?per_page=100&page={page}") or []
        r['assets'] += got
        if len(got) < 100: break
    return r

queue, posted = load('queue.json', []), {p['file'] for p in load('posted.json', [])}
caps = load('captions.json', {})
def overlay_for(f):
    """The on-screen line for a 1 minute reel: the reels from reel-031 on take the lines in turn (Tal 28/11/2026)."""
    if f.startswith('couple-'):   # couple reels (Tal 29/11/2026): their own approved lines, overlays/couple-NN.png
        cl = caps.get('couple_lines') or []; corder = [q['file'] for q in queue if q['file'].startswith('couple-')]
        if not cl or f not in corder: return None, None
        k = corder.index(f) % len(cl); return os.path.join(here, 'overlays', f'couple-{k + 1:02d}.png'), cl[k]
    q = next((x for x in queue if x['file'] == f), {})
    if q.get('fmt'):   # Tal 19/12/2026 growth plan: the queue entry says its format; Tonight's Tank has no text, the others carry one approved line (captions.json "lines")
        code = q.get('line')
        if q['fmt'] == 'tank':   # Tal 21/12/2026 "add the line": a small "A different tank every night" for the first 6 s, high and clear of the jellyfish
            return None, None   # 01/01/2027 Tal: the line "A different tank every night" is useless, no more; Tonight's Tank is text-free again
        if not code: return None, None
        return os.path.join(here, 'overlays', f'{code}.png'), caps['lines'][code]
    lines = caps.get('overlays') or []
    if f.startswith('orbit-'):   # 18/12/2026 orbit reels (18 s, like the hook reels): an approved line from the first frame, rotating; send/save line at the end
        oorder = [q['file'] for q in queue if q['file'].startswith('orbit-')]
        if f not in oorder or not lines: return None, None
        k = [1, 7, 8, 3, 6][oorder.index(f) % 5] - 1
        return os.path.join(here, 'overlays', f'{k + 1:02d}.png'), lines[k]
    if f.startswith('hook-'):   # 02/12/2026 hook test (short reels): an approved line at the start, rotating; the send-it line is added at the end by burn()
        horder = [q['file'] for q in queue if q['file'].startswith('hook-')]
        if f not in horder or not lines: return None, None
        i = horder.index(f)
        if f >= 'hook-335.mp4':   # 14/12/2026 test: every other close-up reel OPENS with a send-it line (shares count most for reach)
            j = int(f[5:8]) - 335; k = ([2, 5][(j // 2) % 2] if j % 2 == 0 else [1, 7, 8, 3, 6][(j // 2) % 5]) - 1
        else: k = [1, 7, 8, 3, 6][i % 5] - 1
        return os.path.join(here, 'overlays', f'{k + 1:02d}.png'), lines[k]
    order = [q['file'] for q in queue if q['file'] >= 'reel-031.mp4']
    if not lines or f not in order: return None, None
    k = order.index(f) % len(lines); return os.path.join(here, 'overlays', f'{k + 1:02d}.png'), lines[k]
def burn(src, f):
    png, text = overlay_for(f)
    if png is None: return src
    os.makedirs(os.path.join(here, '.work'), exist_ok=True); out = os.path.join(here, '.work', f)
    if os.path.basename(png) == 'TANK-v2.png':   # from the first frame to 6 s, then fades (watch time is about 3 s; later a jellyfish can swim into it)
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', src, '-framerate', '30', '-loop', '1', '-t', '6.5', '-i', png, '-filter_complex', '[1:v]format=rgba,fade=t=out:st=5.5:d=0.8:alpha=1[o];[0:v][o]overlay=0:0:eof_action=pass,format=yuv420p[v]',
            '-map', '[v]', '-map', '0:a', '-c:v', 'libx264', '-profile:v', 'high', '-preset', 'medium', '-crf', '20', '-maxrate', '12M', '-bufsize', '24M', '-c:a', 'copy', '-movflags', '+faststart', out], check=True)
        print('  tank line'); return out
    if next((x for x in queue if x['file'] == f), {}).get('fmt'):   # growth plan (19/12/2026): one line, 0.3 to 4.6 s, nothing at the end
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', src, '-framerate', '30', '-loop', '1', '-t', '5', '-i', png,
            '-filter_complex', '[1:v]format=rgba,fade=t=in:st=0.3:d=0.6:alpha=1,fade=t=out:st=3.9:d=0.7:alpha=1[o];[0:v][o]overlay=0:0:eof_action=pass,format=yuv420p[v]',
            '-map', '[v]', '-map', '0:a', '-c:v', 'libx264', '-profile:v', 'high', '-preset', 'medium', '-crf', '20', '-maxrate', '12M', '-bufsize', '24M', '-c:a', 'copy', '-movflags', '+faststart', out], check=True)
        print('  line', os.path.basename(png), text); return out
    if f.startswith(('hook-', 'orbit-')):   # 18 s: start line 0.3 to 3.8 s, "send this to someone" line 12.5 to 18 s (orbit reels too, 18/12/2026)
        horder = [q['file'] for q in queue if q['file'].startswith(f[:f.index('-') + 1])]
        cta = os.path.join(here, 'overlays', ['02.png', '05.png'][horder.index(f) % 2])
        if os.path.basename(png) in ('02.png', '05.png'): cta = os.path.join(here, 'overlays', '03.png')   # opened with a send line: end on "save this"
        fin = 'fade=t=in:st=0.3:d=0.6:alpha=1,' if f.startswith('hook-') and f < 'hook-335.mp4' else ''   # 14/12/2026: from hook-335 the line is there from the first frame
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', src, '-framerate', '30', '-loop', '1', '-t', '4', '-i', png, '-framerate', '30', '-loop', '1', '-t', '5.5', '-i', cta,
            '-filter_complex', '[1:v]format=rgba,' + fin + 'fade=t=out:st=3.0:d=0.8:alpha=1[o];[2:v]format=rgba,setpts=PTS+12.5/TB,fade=t=in:st=12.5:d=0.8:alpha=1,fade=t=out:st=16.9:d=0.9:alpha=1[c];[0:v][o]overlay=0:0:eof_action=pass[a];[a][c]overlay=0:0:eof_action=pass,format=yuv420p[v]',
            '-map', '[v]', '-map', '0:a', '-c:v', 'libx264', '-profile:v', 'high', '-preset', 'medium', '-crf', '20', '-maxrate', '12M', '-bufsize', '24M', '-c:a', 'copy', '-movflags', '+faststart', out], check=True)
        print('  hook lines', os.path.basename(png), os.path.basename(cta)); return out
    # Tal 28/11/2026 "do the follow up": the follow line fades in at 52 s and stays to the end (the opening line is back as the reel loops)
    follow = os.path.join(here, 'overlays', 'follow.png'); fx = '[0:v][o]overlay=0:0:eof_action=pass'
    extra = ['-framerate', '30', '-loop', '1', '-t', '9', '-i', follow] if os.path.exists(follow) else []
    if extra: fx = '[2:v]format=rgba,setpts=PTS+51/TB,fade=t=in:st=52:d=1.2:alpha=1[f];' + fx + '[a];[a][f]overlay=0:0:eof_action=pass'
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', src, '-framerate', '30', '-loop', '1', '-t', '6', '-i', png, *extra,
        '-filter_complex', '[1:v]format=rgba,fade=t=in:st=0.3:d=0.8:alpha=1,fade=t=out:st=4.2:d=0.9:alpha=1[o];' + fx + ',format=yuv420p[v]',
        '-map', '[v]', '-map', '0:a', '-c:v', 'libx264', '-profile:v', 'high', '-preset', 'medium', '-crf', '20', '-maxrate', '12M', '-bufsize', '24M',
        '-c:a', 'copy', '-movflags', '+faststart', out], check=True)
    print('  line', os.path.basename(png), text); return out
todo = [q['file'] for q in queue if q['file'] not in posted and not q.get('hold')]   # held Reels are not uploaded (Tal 20/12/2026)
cmd = sys.argv[1] if len(sys.argv) > 1 else ''
if cmd == 'upload':
    r = release(); have = {a['name'] for a in r['assets']}
    for f in todo:
        if f in have: continue
        src = finished(f)
        if not src: print('not rendered yet:', f); continue
        src = burn(src, f)
        data = open(src, 'rb').read()
        for attempt in (1, 2, 3):   # 22/12/2026: the file on the release must be the whole file (size compared; a short one is removed and sent again)
            a = api('POST', f"https://uploads.github.com/repos/{REPO}/releases/{r['id']}/assets?name={f}", data, 'video/mp4')
            if a.get('size') == len(data): break
            print('  on the release:', a.get('size'), 'bytes, sent:', len(data), '- sending again'); api('DELETE', f"/repos/{REPO}/releases/assets/{a['id']}")
        else: raise SystemExit(f'{f}: the upload did not arrive whole in three tries')
        print('uploaded', f, os.path.getsize(src) // 1024, 'KB', flush=True); have.add(f)
        if src.startswith(os.path.join(here, '.work')): os.remove(src)
    # covers (Tal 28/11/2026: option C, the reel's own line): reel-NNN.jpg next to each 1 minute reel
    for f in todo:
        jpg = f[:-4] + '.jpg'; k, text = overlay_for(f)
        if k is not None and os.path.basename(k) == 'TANK-v2.png': continue   # Tonight's Tank keeps a text-free cover
        if k is None or jpg in have or f not in have: continue
        src = finished(f)
        if not src: continue
        out = os.path.join(here, '.work', jpg); os.makedirs(os.path.dirname(out), exist_ok=True)
        subprocess.run([os.path.join(here, '.venv', 'bin', 'python'), os.path.join(here, 'make_cover.py'), src, text, out], check=True)
        api('POST', f"https://uploads.github.com/repos/{REPO}/releases/{r['id']}/assets?name={jpg}", open(out, 'rb').read(), 'image/jpeg')
        print('cover', jpg, text, flush=True); os.remove(out)
elif cmd == 'reburn':   # Tal 28/11/2026: put the follow line on the reels already waiting on the release, next to post first
    r = release(); assets = {a['name']: a for a in r['assets']}
    for f in todo:
        if f not in assets or overlay_for(f)[0] is None: continue
        if os.environ.get('ONLY_FMT') and next((x for x in queue if x['file'] == f), {}).get('fmt') != os.environ['ONLY_FMT']: continue   # e.g. ONLY_FMT=tank (21/12/2026)
        src = finished(f)
        if not src: continue
        out = burn(src, f)
        api('DELETE', f"/repos/{REPO}/releases/assets/{assets[f]['id']}")
        api('POST', f"https://uploads.github.com/repos/{REPO}/releases/{r['id']}/assets?name={f}", open(out, 'rb').read(), 'video/mp4')
        print('reburned', f, os.path.getsize(out) // 1024, 'KB', flush=True); os.remove(out)
elif cmd == 'fetch':
    if not todo: raise SystemExit('Reel bank is empty: render and upload a new batch (see README).')
    f = todo[0]; a = next((a for a in release()['assets'] if a['name'] == f), None)
    if not a: raise SystemExit(f'{f} is not on the release: run "python3 release.py upload" on the Mac.')
    os.makedirs(os.path.join(here, 'reels'), exist_ok=True)
    urllib.request.urlretrieve(a['browser_download_url'], os.path.join(here, 'reels', f))   # public repo: no auth needed
    print('fetched', f, os.path.getsize(os.path.join(here, 'reels', f)) // 1024, 'KB')
elif cmd == 'delete-posted':
    broken = {p['file'] for p in json.load(open(os.path.join(here, 'posted.json'))) if p.get('broken')}   # 22/12/2026: kept for a second post (check_posted.py)
    for a in release()['assets']:
        if a['name'] in broken: print('kept on the release (broken on Instagram, to post again):', a['name']); continue
        if a['name'] in posted or a['name'][:-4] + '.mp4' in posted: api('DELETE', f"/repos/{REPO}/releases/assets/{a['id']}"); print('removed from release', a['name'])
else: raise SystemExit(__doc__)
