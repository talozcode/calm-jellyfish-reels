"""Look after comments on @calm_jellyfish (14/12/2026, Tal: "do 1-5", item 5). Runs hourly from watchdog.yml.
- A genuine comment from the last 14 days gets ONE short reply, and only when one of Tal's approved lines (C1-C5, 19/12/2026) really fits what the
  person wrote. 23/12/2026: until today the line was picked by a hash of the comment id, so "Amazing 😍" and "So fairy 😍" both got
  "I'll put that in a tank" (Tal 20/12: "you're an AI, not a bot. match yourself to the post"). Now pick() reads the comment:
  a question, a long comment, or anything no line fits gets NO automatic reply and is printed as NEEDS A WRITTEN REPLY (Claude writes those in a round).
  One automatic reply per person per 24 hours: someone who leaves three comments in a minute does not get three canned lines.
- Obvious spam ("send me this post", "forward this to @...", promo or link comments) is hidden, not deleted, so it can be shown again in the app.
Env: IG_ACCESS_TOKEN, IG_USER_ID. DRY_RUN=1 prints what it would do. LIST=1 prints every comment with its state and does nothing.
Self-test of the matching, no network: python3 comments.py test"""
import os, re, sys, json, time, calendar, urllib.request, urllib.parse, urllib.error
ME = 'calm_jellyfish'
C1, C2, C3 = "thank you, I'm really glad it helped 🤍", "I'll put that in a tank 🪼", "that one's my favourite too 🌙"     # Tal 19/12/2026 approved C1-C5 (maker voice)
C4 = "I'm glad you found it. It's there whenever you need it 🌊"
# 01/01/2027 Tal: the replies all said "thank you for watching it with me", "very bot-like". Praise now gets one of many short, varied lines (picked by comment id).
C5 = ['glad you like it 🪼', 'haha thank you 🫧', 'that made my day 🤍', 'you have good taste 😄🪼', 'so happy you stopped by 💙', 'aw, thank you 🌊',
      'this one was fun to make 🫧', 'thanks for saying so 🪼', 'appreciate you 🤍', 'love that you like it ✨', 'you made me smile 🫧', 'thank you, enjoy the night 🌙']
ASKED = {'name': ['love that name 🫧', 'ok that suits them 😂🪼', 'adding it to the list 🫧'],
         'which': ['good pick 🪼💗', 'love that one 💙', 'ooh good choice 🪼'],
         'colour': ['love that colour for today ✨', 'good one 💙🫧', 'ooh noted 🩷🪼']}
SPAM = re.compile(r'send me|forward|frward|promot|collab|dm (me|us)|check (my|our)|http|www\.|\.com|follow (me|back)|earn|crypto|giveaway', re.I)
COLOUR = re.compile(r'\b(blue|violet|purple|pink|amber|green|red|orange|yellow|teal|white|gold|golden|turquoise|indigo|lilac|magenta|aqua)\b', re.I)
WHICH = re.compile(r'\b(\d+|first|second|third|fourth|last|left|right|top|bottom|middle|one|two|three|four|five|six|both)\b', re.I)
SUGGEST = re.compile(r'\b(can|could|would) you\b|\bplease (do|make|post|try)\b|\byou should\b|would love (to see|a|an|more)\b|\bmore\b.{0,30}\bplease\b|\bnext (time|one)\b', re.I)
NEEDED = re.compile(r"\bneed(ed)? (this|that|it)\b|just what i|right on time|exactly what i", re.I)
FAV = re.compile(r'favou?rite|all day|on repeat|for hours|best one|obsessed', re.I)
HELPED = re.compile(r'relax|calm|peace|sooth|helped|helps|sleep|anxi|stress|breath', re.I)
PRAISE = re.compile(r'amazing|beautiful|wow|mesmeri[sz]|gorgeous|stunning|lovely|magic|pretty|cool|nice|love|great|awesome|incredible|dream|wonderful|perfect|fairy|hypnoti|[😍🤩❤💙💜🩷🧡🤍💛💚✨🔥👏🙌🥹🪼🫶]', re.I)

def pick(text, ask, cid='0'):
    """The approved line that fits this comment, or None (= no automatic reply; a written one is needed)."""
    t = (text or '').strip()
    if not t or '?' in t or len(t) > 120: return None
    k = sum(map(ord, cid))
    if ask == 'colour' and COLOUR.search(t): return ASKED['colour'][k % 3]
    if ask == 'which' and (WHICH.search(t) or COLOUR.search(t)): return ASKED['which'][k % 3]
    if ask == 'name' and len(t.split()) <= 3 and re.search(r'[A-Za-z]', t) and not (PRAISE.search(t) or HELPED.search(t)): return ASKED['name'][k % 3]
    if SUGGEST.search(t): return C2
    if NEEDED.search(t): return C4
    if FAV.search(t): return C3
    if HELPED.search(t): return C1
    if PRAISE.search(t): return C5[k % len(C5)]
    return None

if sys.argv[1:] == ['test']:
    cases = [('Amazing 😍😍😍😍', None, C5), ('So fairy😍😍😍😍', None, C5), ('Wow😍😍😍😍', None, C5), ('Mesmerising. 😍', 'which', C5),
             ('Great view for a little breath work! Happy Aloha Friday!❤️🌺🤙🏼', 'which', C1), ('I could watch this all day. 😍', None, C3),
             ('So relaxing ❤️', 'colour', C1), ('violet today 💜', 'colour', 'ASKED'), ('the second one', 'which', 'ASKED'), ('Blobby', 'name', 'ASKED'),
             ('Beautiful', 'name', C5), ('can you do a pink one', None, C2), ('I needed this tonight', None, C4), ('how do you make these?', None, None),
             ('what app is this', None, None), ('😴😴😴 That works Lol Good vibes!', None, None), ('🪼', None, C5), ('ok', None, None),
             ('x' * 130 + ' beautiful', None, None), ('', None, None)]
    bad = 0
    for text, ask, want in cases:
        got = pick(text, ask, 'c1'); ok = (got in ASKED.get(ask, [])) if want == 'ASKED' else (got in C5 if want is C5 else got == want)
        bad += not ok; print('ok ' if ok else 'BAD', repr(text[:50]), ask, '->', got)
    print('self-test', 'FAILED' if bad else 'passed', f'({len(cases) - bad} of {len(cases)})'); sys.exit(1 if bad else 0)

T, U, API = os.environ['IG_ACCESS_TOKEN'], os.environ['IG_USER_ID'], 'https://graph.facebook.com/v24.0'
DRY, LIST = os.environ.get('DRY_RUN') == '1', os.environ.get('LIST') == '1'
try: POSTED = {x['media_id']: x for x in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'posted.json')))}
except Exception: POSTED = {}

def call(method, path, **p):
    p['access_token'] = T; data = urllib.parse.urlencode(p).encode()
    url = f'{API}/{path}' + ('' if method == 'POST' else '?' + data.decode())
    try:
        with urllib.request.urlopen(urllib.request.Request(url, data=data if method == 'POST' else None, method=method), timeout=60) as r: return json.load(r)
    except urllib.error.HTTPError as e: print('error', method, path, e.code, e.read().decode()[:200]); return {}
def ts(s): return calendar.timegm(time.strptime(s[:19], '%Y-%m-%dT%H:%M:%S'))

now = time.time(); since = now - 14 * 86400; done = 0; rows = []
# the comment's own date decides, not the Reel's: a new comment on an old Reel used to be skipped (the 300 newest posts are looked at)
media, r = [], call('GET', f'{U}/media', fields='id,timestamp,comments_count', limit=100)
while r.get('data') and len(media) < 300:      # up to the 300 newest posts, a page of 100 at a time
    media += r['data']; nxt = r.get('paging', {}).get('next')
    if not nxt: break
    try: r = json.load(urllib.request.urlopen(nxt, timeout=60))
    except Exception: break
for m in media:
    if not m.get('comments_count'): continue
    for c in call('GET', f"{m['id']}/comments", fields='id,text,username,hidden,timestamp,replies{username,timestamp}', limit=50).get('data', []):
        rows.append((m, c))
# who already got a reply from us in the last 24 hours (automatic or written)
recent = {c.get('username') for m, c in rows for r in c.get('replies', {}).get('data', []) if r.get('username') == ME and ts(r['timestamp']) > now - 86400}
todo = []
for m, c in sorted(rows, key=lambda x: x[1]['timestamp']):
    text, who = (c.get('text') or '').strip(), c.get('username', '')
    file = (POSTED.get(m['id']) or {}).get('file', m['id']); reps = c.get('replies', {}).get('data', [])
    ours = any(r.get('username') == ME for r in reps); bare_mention = re.fullmatch(r'(@[\w.]+\s*)+', text) is not None
    if LIST:
        state = 'ours' if who == ME else 'hidden' if c.get('hidden') else 'tag' if bare_mention else 'replied' if ours else 'NO REPLY'
        print(f"[{state}] {c['timestamp'][:16]} {file} | {who}: {text!r}"); continue
    if who == ME or c.get('hidden'): continue
    if SPAM.search(text):
        print('hide spam', who, repr(text[:60]))
        if not DRY: call('POST', c['id'], hide='true')
        continue
    if bare_mention or ours or ts(c['timestamp']) < since: continue   # a friend tagging a friend needs no reply
    msg = pick(text, (POSTED.get(m['id']) or {}).get('ask'), c['id'])
    if msg is None or who in recent: todo.append(f"{c['timestamp'][:16]} {file} | {who}: {text!r}" + (' (already answered once today)' if who in recent and msg else '')); continue
    print('reply', who, repr(text[:60]), '->', msg)
    if not DRY: call('POST', f"{c['id']}/replies", message=msg)
    recent.add(who); done += 1
    if done >= 10: print('10 replies this run; the rest next hour'); break
for x in todo: print('NEEDS A WRITTEN REPLY', x)
print('comments checked')
