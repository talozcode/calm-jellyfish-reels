"""Post the next Instagram story (Tal 29/11/2026: "stories every 4 hours"). Runs on GitHub (stories.yml).
Takes the first file in stories.json that is not in storied.json, posts it from the public release link, logs it in storied.json,
then removes it from the release. Stories carry no caption; the API cannot add stickers or links.
Env: IG_ACCESS_TOKEN, IG_USER_ID, GH_TOKEN, REPO, DRY_RUN=1 (create the container, do not publish)."""
import json, os, sys, time, urllib.parse, urllib.request, urllib.error
here = os.path.dirname(os.path.abspath(__file__))
T, U = os.environ['IG_ACCESS_TOKEN'], os.environ['IG_USER_ID']; API = 'https://graph.facebook.com/v24.0'
DRY = os.environ.get('DRY_RUN') == '1'; REPO = os.environ.get('REPO', 'talozcode/calm-jellyfish-reels')
load = lambda f: json.load(open(os.path.join(here, f))) if os.path.exists(os.path.join(here, f)) else []
items, done = load('stories.json'), load('storied.json')
todo = [s for s in items if s['file'] not in {d['file'] for d in done}]
if not todo: print('No stories left: run make_stories.py on the Mac.'); sys.exit(0)
s = todo[0]
gap = float(os.environ.get('MIN_GAP_HOURS', '2'))   # a late GitHub backup run must not post right after the Mac-started one
if done:
    import calendar
    if time.time() - calendar.timegm(time.strptime(done[-1]['at'], '%Y-%m-%d %H:%M UTC')) < gap * 3600 and not DRY:
        print(f'last story under {gap} h ago: skipped'); sys.exit(0)

def call(method, url, params):
    data = urllib.parse.urlencode(params).encode()
    req = urllib.request.Request(url if method == 'POST' else url + '?' + data.decode(), data=data if method == 'POST' else None, method=method)
    try:
        with urllib.request.urlopen(req, timeout=120) as r: return json.loads(r.read())
    except urllib.error.HTTPError as e: raise SystemExit(f'{method} {url} -> {e.code} {e.read().decode()[:400]}')

url = f"https://github.com/{REPO}/releases/download/reels/{s['file']}"
params = {'media_type': 'STORIES', 'access_token': T, ('image_url' if s['kind'] == 'image' else 'video_url'): url}
c = call('POST', f'{API}/{U}/media', params); print('container', c['id'], s['file'], s['from'])
for _ in range(60):
    st = call('GET', f"{API}/{c['id']}", {'fields': 'status_code,status', 'access_token': T})
    if st.get('status_code') == 'FINISHED': break
    if st.get('status_code') == 'ERROR': raise SystemExit(f'processing failed: {st}')
    time.sleep(10)
else: raise SystemExit('still processing after 10 minutes')
if DRY: print('dry run: not published'); sys.exit(0)
pub = call('POST', f'{API}/{U}/media_publish', {'creation_id': c['id'], 'access_token': T})
done.append({'file': s['file'], 'media_id': pub['id'], 'at': time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime())})
json.dump(done, open(os.path.join(here, 'storied.json'), 'w'), indent=1)
print('published story', pub['id'], '|', len(todo) - 1, 'stories left')
# remove the posted file from the release
tok = os.environ.get('GH_TOKEN') or os.environ.get('GITHUB_PAT_TALOZCODE')
h = {'Authorization': f'Bearer {tok}', 'Accept': 'application/vnd.github+json'}
rel = json.loads(urllib.request.urlopen(urllib.request.Request(f'https://api.github.com/repos/{REPO}/releases/tags/reels', headers=h)).read())
assets = []
for page in range(1, 20):   # every page: more than 100 files on the release
    got = json.loads(urllib.request.urlopen(urllib.request.Request(f"https://api.github.com/repos/{REPO}/releases/{rel['id']}/assets?per_page=100&page={page}", headers=h)).read())
    assets += got
    if len(got) < 100: break
for a in assets:
    if a['name'] == s['file']:
        urllib.request.urlopen(urllib.request.Request(f"https://api.github.com/repos/{REPO}/releases/assets/{a['id']}", headers=h, method='DELETE')); print('removed from release', s['file'])
