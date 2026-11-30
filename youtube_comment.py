"""Posts one question comment on each long video once it is public (Tal 30/11/2026: comment access granted).
Comments help YouTube recommend a video. Pinning is not in the API: Tal pins by hand (three dots, Pin).
Runs in post.yml every 2 h; records the comment id in yt_long.json so each video gets exactly one."""
import json, os, urllib.error, urllib.parse, urllib.request
here = os.path.dirname(os.path.abspath(__file__))
QUESTIONS = ['Which jellyfish is your favourite? 🪼',
             'What are you using this for today: sleep, study or a calm moment? 🪼',
             'Where in the world are you watching from? 🌊']
p = os.path.join(here, 'yt_long.json'); log = json.load(open(p))
todo = [e for e in log if not e.get('comment') and not e.get('withdrawn')]
if not todo: raise SystemExit('no long video waiting for a comment')
t = json.load(urllib.request.urlopen('https://oauth2.googleapis.com/token', urllib.parse.urlencode({
    'client_id': os.environ['YT_CLIENT_ID'], 'client_secret': os.environ['YT_CLIENT_SECRET'],
    'refresh_token': os.environ['YT_REFRESH_TOKEN'], 'grant_type': 'refresh_token'}).encode()))['access_token']
A = {'Authorization': 'Bearer ' + t}
for e in todo:
    v = json.load(urllib.request.urlopen(urllib.request.Request(
        f"https://www.googleapis.com/youtube/v3/videos?part=status&id={e['id']}", headers=A)))['items']
    if not v or v[0]['status']['privacyStatus'] != 'public': print(e['id'], 'not public yet'); continue
    q = QUESTIONS[log.index(e) % len(QUESTIONS)]
    body = {'snippet': {'videoId': e['id'], 'topLevelComment': {'snippet': {'textOriginal': q}}}}
    try:
        r = json.load(urllib.request.urlopen(urllib.request.Request('https://www.googleapis.com/youtube/v3/commentThreads?part=snippet',
            json.dumps(body).encode(), {**A, 'Content-Type': 'application/json'})))
        e['comment'] = r['id']; e['comment_text'] = q; print(e['id'], 'comment posted:', q)
    except urllib.error.HTTPError as err: print(e['id'], 'comment failed', err.code, err.read().decode()[:200])
json.dump(log, open(p, 'w'), indent=1, ensure_ascii=False)
