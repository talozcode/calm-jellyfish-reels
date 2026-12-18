"""Move the website line to the TOP of every YouTube description (Tal 18/12/2026 picked "YouTube -> website": the link was at the bottom,
below the fold). Only reorders the already-approved line ("The live aquarium, where you can touch the jellyfish, is free at
https://calmjellyfish.com" and its translations); titles, tags and everything else stay as they are.
  python3 youtube_link_first.py templates   rewrite yt_seo.json (new uploads, all languages)
  python3 youtube_link_first.py videos      update the channel and every video already up (description + translations only)
Mac, vault env: ~/.config/claude-vault/calmjellyfish-youtube.env"""
import json, os, sys, urllib.request, urllib.parse, urllib.error
here = os.path.dirname(os.path.abspath(__file__))
def first(d):
    if not isinstance(d, str) or 'calmjellyfish.com' not in d: return d
    lines = d.split('\n'); i = next(k for k, l in enumerate(lines) if 'calmjellyfish.com' in l)
    if i == 0: return d
    line = lines.pop(i); body = '\n'.join(lines)
    while '\n\n\n' in body: body = body.replace('\n\n\n', '\n\n')
    return line + '\n\n' + body.strip('\n')
if sys.argv[1] == 'templates':
    p = os.path.join(here, 'yt_seo.json'); s = json.load(open(p)); n = 0
    keys = ('short_description', 'couple_description', 'long_description', 'channel_description')
    for k in keys:
        if k in s: s[k] = first(s[k]); n += 1
    for l, v in s['langs'].items():
        for k in keys:
            if k in v: v[k] = first(v[k]); n += 1
    json.dump(s, open(p, 'w'), indent=1, ensure_ascii=False); print('templates', n); print(s['short_description']); sys.exit()
tok = json.load(urllib.request.urlopen(urllib.request.Request('https://oauth2.googleapis.com/token', data=urllib.parse.urlencode({
    'client_id': os.environ['YT_CLIENT_ID'], 'client_secret': os.environ['YT_CLIENT_SECRET'], 'refresh_token': os.environ['YT_REFRESH_TOKEN'],
    'grant_type': 'refresh_token'}).encode())))['access_token']
A = {'Authorization': 'Bearer ' + tok, 'Content-Type': 'application/json'}
def api(method, path, body=None):
    try: return json.load(urllib.request.urlopen(urllib.request.Request('https://www.googleapis.com/youtube/v3/' + path,
                          data=None if body is None else json.dumps(body).encode(), method=method, headers=A), timeout=60))
    except urllib.error.HTTPError as e: raise SystemExit(f'{method} {path.split("?")[0]} -> {e.code} {e.read().decode()[:400]}')
ch = api('GET', 'channels?part=brandingSettings,localizations&mine=true')['items'][0]
b = ch['brandingSettings']; b['channel']['description'] = first(b['channel'].get('description', ''))
api('PUT', 'channels?part=brandingSettings', {'id': ch['id'], 'brandingSettings': b})
if ch.get('localizations'):
    api('PUT', 'channels?part=localizations', {'id': ch['id'], 'localizations': {l: {**v, 'description': first(v.get('description', ''))} for l, v in ch['localizations'].items()}})
print('channel done')
load = lambda f: json.load(open(os.path.join(here, f))) if os.path.exists(os.path.join(here, f)) else []
ids = [e['id'] for e in load('yt_posted.json') if e.get('id')] + [e['id'] for e in load('yt_long.json') if e.get('id') and not e.get('withdrawn')]
done = same = 0
for k in range(0, len(ids), 50):
    for v in api('GET', 'videos?part=snippet,localizations&id=' + ','.join(ids[k:k + 50])).get('items', []):
        sn = v['snippet']; nd = first(sn.get('description', ''))
        loc = {l: {**x, 'description': first(x.get('description', ''))} for l, x in (v.get('localizations') or {}).items()}
        if nd == sn.get('description') and loc == (v.get('localizations') or {}): same += 1; continue
        body = {'id': v['id'], 'snippet': {'title': sn['title'], 'description': nd, 'categoryId': sn['categoryId'], 'tags': sn.get('tags', []),
                'defaultLanguage': sn.get('defaultLanguage', 'en')}}
        if loc: body['localizations'] = loc
        api('PUT', 'videos?part=snippet' + (',localizations' if loc else ''), body); done += 1
print('videos updated', done, 'already first', same)
