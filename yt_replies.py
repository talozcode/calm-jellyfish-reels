"""YouTube comments on the Calm Jellyfish channel: who has no answer yet, and post written replies (23/12/2026, Tal: "do a round of replies to whoever needs a reply").
  python3 yt_replies.py                 lists every comment thread with its state (OURS / replied / NO REPLY) and the thread id; reads only
  python3 yt_replies.py replies.json    posts replies: [{"thread": "<thread id>", "text": "..."}]; skips a thread that already has our reply
Replies are written by Claude for each comment (short, light, maker's voice); nothing here picks wording.
Env: YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN (vault: calmjellyfish-youtube.env)."""
import json, os, sys, time, urllib.parse, urllib.request, urllib.error
CH = 'UCuaqCTsKRVD9qe3cn-yggaw'
t = json.load(urllib.request.urlopen('https://oauth2.googleapis.com/token', urllib.parse.urlencode({
    'client_id': os.environ['YT_CLIENT_ID'], 'client_secret': os.environ['YT_CLIENT_SECRET'],
    'refresh_token': os.environ['YT_REFRESH_TOKEN'], 'grant_type': 'refresh_token'}).encode()))['access_token']
A = {'Authorization': 'Bearer ' + t}
threads, tok = [], ''
for _ in range(6):
    u = 'https://www.googleapis.com/youtube/v3/commentThreads?' + urllib.parse.urlencode({'part': 'snippet,replies', 'allThreadsRelatedToChannelId': CH, 'maxResults': 100, 'order': 'time', **({'pageToken': tok} if tok else {})})
    r = json.load(urllib.request.urlopen(urllib.request.Request(u, headers=A), timeout=60)); threads += r.get('items', []); tok = r.get('nextPageToken')
    if not tok: break
def state(th):
    s = th['snippet']['topLevelComment']['snippet']
    if s.get('authorChannelId', {}).get('value') == CH: return 'OURS'
    return 'replied' if any(x['snippet'].get('authorChannelId', {}).get('value') == CH for x in th.get('replies', {}).get('comments', [])) else 'NO REPLY'
if len(sys.argv) < 2:
    for th in threads:
        s = th['snippet']['topLevelComment']['snippet']
        print(f"[{state(th)}] {s['publishedAt'][:16]} video {s.get('videoId')} thread {th['id']} | {s['authorDisplayName']}: {s['textOriginal'][:200]!r}")
    raise SystemExit
by = {th['id']: th for th in threads}
for x in json.load(open(sys.argv[1])):
    th = by.get(x['thread'])
    if not th or state(th) != 'NO REPLY': print(x['thread'], 'skipped:', 'not found' if not th else state(th)); continue
    body = {'snippet': {'parentId': x['thread'], 'textOriginal': x['text']}}
    try:
        r = json.load(urllib.request.urlopen(urllib.request.Request('https://www.googleapis.com/youtube/v3/comments?part=snippet', json.dumps(body).encode(), {**A, 'Content-Type': 'application/json'}), timeout=60))
        print('replied', th['snippet']['topLevelComment']['snippet']['authorDisplayName'], '->', x['text'], '|', r['id'])
    except urllib.error.HTTPError as e: print('FAILED', x['thread'], e.code, e.read().decode()[:200])
    time.sleep(12)
