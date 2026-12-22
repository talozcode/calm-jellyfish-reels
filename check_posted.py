"""After a post: is the copy Instagram plays whole?
Why (22/12/2026): tank-694 went out with 1.3 s of picture under 18 s of music. Our file was fine (540 frames); the copy Instagram serves has
290 video packets of which 41 decode. Tal saw it "lagging"; nothing in the pipeline noticed, and the Reel reached 122 people.

Takes the newest entry of posted.json without an "ig_check", downloads Instagram's own copy (media_url, 2 to 3 MB), counts the frames that really
decode (ffprobe -count_frames) and compares the picture with the sound. Writes into that entry:
  "ig_check": {"frames": n, "video_s": x, "audio_s": y, "ok": true|false}
Broken (under 90% of the frames the sound length calls for, or picture over 1 s shorter than sound): also "broken": true, a GitHub issue, and the
file is kept on the release (release.py delete-posted skips broken entries) so it can be posted again once the broken one is deleted by hand
(the API cannot delete a Reel). Always exits 0: a failed check must never stop the rest of the workflow.
Env: IG_ACCESS_TOKEN (or IG_INSIGHTS_TOKEN); GH_TOKEN + REPO for the issue.
CHECK_FILE=tank-694.mp4 checks that entry and prints the result WITHOUT writing or opening an issue (test). BACKFILL=14 checks the last 14 unchecked entries (no issues)."""
import json, os, subprocess, sys, tempfile, time, urllib.request
here = os.path.dirname(os.path.abspath(__file__))
T = os.environ.get('IG_INSIGHTS_TOKEN') or os.environ.get('IG_ACCESS_TOKEN'); API = 'https://graph.facebook.com/v24.0'
pp = os.path.join(here, 'posted.json'); posted = json.load(open(pp))
def probe(path, stream, entries):
    return subprocess.run(['ffprobe', '-v', 'error', '-count_frames', '-select_streams', stream, '-show_entries', 'stream=' + entries, '-of', 'json', path],
                          capture_output=True, text=True).stdout
def check(x):
    url = None
    for _ in range(6):   # the link can take a minute to appear after publishing
        try: url = json.loads(urllib.request.urlopen(f"{API}/{x['media_id']}?fields=media_url&access_token={T}", timeout=40).read()).get('media_url')
        except Exception as e: print('  no answer yet:', str(e)[:80])
        if url: break
        time.sleep(20)
    if not url: return None
    tmp = os.path.join(tempfile.mkdtemp(), 'ig.mp4'); urllib.request.urlretrieve(url, tmp)
    v = json.loads(probe(tmp, 'v:0', 'nb_read_frames,r_frame_rate,duration') or '{}').get('streams', [{}])[0]
    a = json.loads(probe(tmp, 'a:0', 'duration') or '{}').get('streams', [{}])
    os.remove(tmp)
    if not v.get('nb_read_frames'): return None
    n = int(v['nb_read_frames']); num, den = v['r_frame_rate'].split('/'); fps = float(num) / float(den)
    vs = float(v.get('duration') or 0); au = float(a[0]['duration']) if a and a[0].get('duration') else vs
    return {'frames': n, 'video_s': round(vs, 2), 'audio_s': round(au, 2), 'ok': bool(n >= .9 * au * fps and vs >= au - 1.0)}
if subprocess.run(['which', 'ffprobe'], capture_output=True).returncode: print('no ffprobe here: nothing checked'); sys.exit(0)
one = os.environ.get('CHECK_FILE')
if one:
    x = next(p for p in reversed(posted) if p['file'] == one); print(one, check(x)); sys.exit(0)
todo = [p for p in posted if 'ig_check' not in p and p.get('media_id')][-int(os.environ.get('BACKFILL', '1')):]
for x in todo:
    try: r = check(x)
    except Exception as e: print(x['file'], 'check failed:', str(e)[:120]); continue
    if r is None: print(x['file'], 'no copy to check yet'); continue
    x['ig_check'] = r; print(x['file'], r, flush=True)
    if not r['ok']:
        x['broken'] = True; print('BROKEN on Instagram:', x['file'], x.get('permalink'))
        tok = os.environ.get('GH_TOKEN')
        if tok and not os.environ.get('BACKFILL'):
            body = (f"{x['file']} was posted at {x['at']} but the copy Instagram plays is damaged: {r['frames']} frames that decode, picture {r['video_s']} s, "
                    f"sound {r['audio_s']} s.\n\n{x.get('permalink')}\n\nDelete that Reel by hand (the API cannot), then post it again: its file stays on the release.")
            req = urllib.request.Request(f"https://api.github.com/repos/{os.environ.get('REPO', 'talozcode/calm-jellyfish-reels')}/issues", method='POST',
                data=json.dumps({'title': f"Broken on Instagram: {x['file']}", 'body': body}).encode(), headers={'Authorization': f'Bearer {tok}', 'Accept': 'application/vnd.github+json'})
            try: urllib.request.urlopen(req, timeout=60); print('issue opened')
            except Exception as e: print('issue not opened:', str(e)[:100])
json.dump(posted, open(pp, 'w'), indent=1)
