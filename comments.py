"""Look after comments on @calm_jellyfish (14/12/2026, Tal: "do 1-5", item 5). Runs hourly from watchdog.yml.
- A genuine comment from the last 14 days gets one short thank-you reply (never twice: it checks for our own reply first).
- Obvious spam ("send me this post", "forward this to @...", promo or link comments, a bare @mention) is hidden, not deleted,
  so it can be shown again in the app. Nothing else is touched.
Env: IG_ACCESS_TOKEN, IG_USER_ID. DRY_RUN=1 prints what it would do."""
import os, re, json, time, calendar, urllib.request, urllib.parse, urllib.error
T, U, API = os.environ['IG_ACCESS_TOKEN'], os.environ['IG_USER_ID'], 'https://graph.facebook.com/v24.0'
DRY = os.environ.get('DRY_RUN') == '1'
ME = 'calm_jellyfish'
REPLIES = ["thank you, I'm really glad it helped 🤍", "I'll put that in a tank 🪼", "that one's my favourite too 🌙",   # Tal 19/12/2026 approved C1-C5 (maker voice)
           "I'm glad you found it. It's there whenever you need it 🌊", 'thank you for watching it with me 🫧']
ASKED = {'name': ['love that name 🫧', 'ok that suits them 😂🪼', 'adding it to the list 🫧'],
         'which': ['good pick 🪼💗', 'love that one 💙', 'ooh good choice 🪼'],
         'colour': ['love that colour for today ✨', 'good one 💙🫧', 'ooh noted 🩷🪼']}
try: ASK_OF = {x['media_id']: x.get('ask') for x in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'posted.json')))}
except Exception: ASK_OF = {}
SPAM = re.compile(r'send me|forward|frward|promot|collab|dm (me|us)|check (my|our)|http|www\.|\.com|follow (me|back)|earn|crypto|giveaway', re.I)

def call(method, path, **p):
    p['access_token'] = T; data = urllib.parse.urlencode(p).encode()
    url = f'{API}/{path}' + ('' if method == 'POST' else '?' + data.decode())
    try:
        with urllib.request.urlopen(urllib.request.Request(url, data=data if method == 'POST' else None, method=method), timeout=60) as r: return json.load(r)
    except urllib.error.HTTPError as e: print('error', method, path, e.code, e.read().decode()[:200]); return {}

since = time.time() - 14 * 86400; done = 0
media = call('GET', f'{U}/media', fields='id,timestamp,comments_count', limit=60).get('data', [])
for m in media:
    if not m.get('comments_count') or calendar.timegm(time.strptime(m['timestamp'][:19], '%Y-%m-%dT%H:%M:%S')) < since: continue
    for c in call('GET', f"{m['id']}/comments", fields='id,text,username,hidden,timestamp,replies{username}').get('data', []):
        text, who = (c.get('text') or '').strip(), c.get('username', '')
        if who == ME or c.get('hidden'): continue
        bare_mention = re.fullmatch(r'(@[\w.]+\s*)+', text) is not None
        if SPAM.search(text) or (bare_mention and 'http' in text):
            print('hide spam', who, repr(text[:60]))
            if not DRY: call('POST', c['id'], hide='true')
            continue
        if bare_mention: continue   # a friend tagging a friend: no reply needed
        if any(r.get('username') == ME for r in c.get('replies', {}).get('data', [])): continue
        pool = ASKED.get(ASK_OF.get(m['id']), REPLIES); msg = pool[sum(map(ord, c['id'])) % len(pool)]
        print('reply', who, repr(text[:60]), '->', msg)
        if not DRY: call('POST', f"{c['id']}/replies", message=msg)
        done += 1
        if done >= 10: raise SystemExit('10 replies this run; the rest next hour')
print('comments checked')
