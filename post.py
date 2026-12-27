"""Post the next reel from the bank to Instagram @calm_jellyfish (runs daily on GitHub Actions).
Instagram fetches each video from the public GitHub release (release.py).
Env: IG_ACCESS_TOKEN, IG_USER_ID (repo secrets). DRY_RUN=1 does everything except the final publish.
Files: queue.json (order, cover frame), captions.json (approved wording), posted.json (log, committed back by the workflow)."""
import json, os, subprocess, sys, time, urllib.request, urllib.parse, urllib.error
API = 'https://graph.facebook.com/v24.0'
T, U = os.environ['IG_ACCESS_TOKEN'], os.environ['IG_USER_ID']
DRY = os.environ.get('DRY_RUN') == '1'
here = os.path.dirname(os.path.abspath(__file__))
load = lambda f, d: json.load(open(os.path.join(here, f))) if os.path.exists(os.path.join(here, f)) else d

def call(method, url, data=None, headers=None, body=None):
    if data is not None: body = urllib.parse.urlencode(data).encode()
    req = urllib.request.Request(url, data=body, method=method, headers=headers or {})
    try: return json.load(urllib.request.urlopen(req, timeout=300))
    except urllib.error.HTTPError as e: raise SystemExit(f'{method} {url.split("?")[0]} -> {e.code} {e.read().decode()[:500]}')

queue, caps, posted = load('queue.json', []), load('captions.json', {}), load('posted.json', [])
if str(caps.get('status', '')).startswith('DRAFT') and not DRY:
    print('Captions are still a draft (waiting for Tal). Nothing posted.'); sys.exit(0)
# never two posts too close together (the Mac and GitHub can both post; Tal's extra runs pass MIN_GAP_HOURS=2)
gap = float(os.environ.get('MIN_GAP_HOURS', '12'))
import calendar, datetime as _dt
now = float(os.environ.get('NOW_TS') or time.time())   # NOW_TS: tests only
last = calendar.timegm(time.strptime(posted[-1]['at'], '%Y-%m-%d %H:%M UTC')) if posted else 0
if posted and not DRY:
    if now - last < gap * 3600:
        print(f"Last post was at {posted[-1]['at']}, under {gap:g} h ago. Nothing posted."); open(os.path.join(here, '.skipped'), 'w').write('1'); sys.exit(0)
# ONE POST PER SLOT (22/12/2026). GitHub's own schedule is only the backup for the Mac's on-time start and runs 3 to 6.5 h late. With two slots a day
# the 6 h gap rule let that late run post an extra Reel (21/12: 17:13 and again 23:31 UTC), which then blocked the on-time 08:12 Bangkok post, so Reels
# went out at 06:31 and 14:31 Bangkok. Now a run belongs to the latest slot start before it (SLOT_UTC "1:12,17:12") and posts only if nothing has been
# posted since that start. EXTRA=1 (an extra post Tal asked for) skips this rule.
slot_start = None
if os.environ.get('SLOT_UTC'):
    d0 = _dt.datetime.fromtimestamp(now, _dt.timezone.utc); starts = []
    for off in (0, -1):
        for hm in os.environ['SLOT_UTC'].split(','):
            h, m = map(int, hm.split(':')); t = (d0 + _dt.timedelta(days=off)).replace(hour=h, minute=m, second=0, microsecond=0)
            if t.timestamp() <= now + 120: starts.append(t)   # a start up to two minutes early still belongs to its slot
    slot_start = max(starts)
    claimed = any(p.get('claims') == f"{slot_start:%Y-%m-%d %H:%M}" for p in posted[-3:])   # 24/12/2026: a Reel posted early on Tal's word takes this slot
    if posted and not DRY and os.environ.get('EXTRA') != '1' and (last >= slot_start.timestamp() - 300 or claimed):
        print(f"The slot that began {slot_start:%Y-%m-%d %H:%M} UTC already has its Reel ({posted[-1]['file']} at {posted[-1]['at']}). Nothing posted.")
        open(os.path.join(here, '.skipped'), 'w').write('1'); sys.exit(0)
done = {p['file'] for p in posted}
todo = [q for q in queue if q['file'] not in done and not q.get('hold')]   # "hold": true = Tal has not said post yet (Santa hat Reel, 20/12/2026)
if not todo: raise SystemExit('Reel bank is empty: render a new batch (see README).')
def on_release(f):   # Tal 29/11/2026: a reel still rendering must not block posting; take the next one that is uploaded
    try: return urllib.request.urlopen(urllib.request.Request(f"https://github.com/{os.environ.get('REPO', 'talozcode/calm-jellyfish-reels')}/releases/download/reels/{f}", method='HEAD'), timeout=30).status == 200
    except Exception: return False
# Tal 19/12/2026 growth plan: the slot (feature 00:12 / night 08:12 Bangkok) and the Bangkok weekday pick the format (captions.json "schedule")
bkk = (slot_start or _dt.datetime.fromtimestamp(now, _dt.timezone.utc)) + _dt.timedelta(hours=7)   # a late backup run still posts its own slot's format
slot = os.environ.get('SLOT') or ('feature' if bkk.hour < 4 or bkk.hour >= 22 else 'day' if 12 <= bkk.hour < 20 else 'night')   # 27/12/2026: 3 a day; 'day' (16:12 Bangkok) has no schedule, so it takes the queue in order
day = os.environ.get('DAY') or bkk.strftime('%a')
want = (caps.get('schedule') or {}).get(slot, {}).get(day, [])
# Tal 20/12/2026: a Reel with "on": "YYYY-MM-DD" (Bangkok date) and optional "slot" posts only in that slot on that day (the Santa hat Reel: Christmas Eve evening in Europe = 00:12 Bangkok on 25/12) and is kept out of every other pick
today = os.environ.get('TODAY') or bkk.strftime('%Y-%m-%d')
dated = [x for x in todo if x.get('on')]
todo = [x for x in todo if not x.get('on') or x['on'] == today]
q = next((x for x in dated if x['on'] == today and x.get('slot', 'feature') == slot and on_release(x['file'])), None)
if q is None:
    for fmt in want:
        q = next((x for x in todo if not x.get('on') and x.get('fmt') == fmt and on_release(x['file'])), None)
        if q: break
if q is None: q = next((x for x in todo[:15] if not x.get('on') and on_release(x['file'])), None) or next(x for x in todo if not x.get('on'))
n = len(posted); print('slot', slot, day, 'wants', want, '->', q['file'], q.get('fmt'))
if q is not todo[0]: print('not uploaded yet, skipped for now:', ', '.join(x['file'] for x in todo[:todo.index(q)]))

# caption: searchable first line (rotates within the reel's kind), the site line, up to 5 hashtags (rotating sets)
lines = caps['first_lines'].get(q['kind']) or caps['first_lines']['tank']   # couple reels have kind 'couple'; their line is set below (fix 30/11)
first = lines[(n // 2) % len(lines)] if q['kind'] == 'closeup' else lines[n % len(lines)]
tags = caps['hashtag_sets'][n % len(caps['hashtag_sets'])]
if q.get('tags'): tags = q['tags']   # a Reel's own hashtags (the Santa hat Reel)
couple_order = [x['file'] for x in queue if x['file'].startswith('couple-')]   # couple reels (Tal 29/11/2026): the line is the first line
if q['file'] in couple_order:
    first = caps['couple_lines'][couple_order.index(q['file']) % len(caps['couple_lines'])]
    tags = caps['couple_hashtags'][n % len(caps['couple_hashtags'])]
assert len(tags) <= 5
# Tal 16/12/2026: every third reel says it is a free website you can touch (never a trial reel: those are n % 3 == 1)
site = caps['web_line'] if caps.get('web_line') and n % 3 == 2 else caps['site_line']
follow = (caps.get('follow_caption', '') + '\n\n') if caps.get('follow_caption') else ''   # Tal 28/11/2026: "do the follow up"
share = (caps['share_caption'] + '\n\n') if caps.get('share_caption') else ''   # 14/12/2026: shares by message count most for reach
caption = f"{first}\n\n{share}{follow}{site}\n\n" + ' '.join('#' + t for t in tags)

# Instagram fetches the reel from the public release (its on-screen line is already burned in by release.py upload)
REPO = os.environ.get('REPO', 'talozcode/calm-jellyfish-reels')
overlay = None
lines = caps.get('overlays') or []; order = [x['file'] for x in queue if x['file'] >= 'reel-031.mp4']
if lines and q['file'] in order: overlay = lines[order.index(q['file']) % len(lines)]
if q['file'] in couple_order: overlay = first
if q['file'].startswith('hook-'):   # the opening line burned in by release.py (same rule), logged for the 14/12/2026 send-line test
    j = int(q['file'][5:8]); hk = [x['file'] for x in queue if x['file'].startswith('hook-')]
    if j >= 335: kk = [2, 5][((j - 335) // 2) % 2] if (j - 335) % 2 == 0 else [1, 7, 8, 3, 6][((j - 335) // 2) % 5]
    else: kk = [1, 7, 8, 3, 6][hk.index(q['file']) % 5]
    overlay = caps['overlays'][kk - 1]
if q['file'].startswith('orbit-'):   # 18/12/2026 orbit reels: the opening line burned in by release.py (same rule)
    ok = [x['file'] for x in queue if x['file'].startswith('orbit-')]
    overlay = caps['overlays'][[1, 7, 8, 3, 6][ok.index(q['file']) % 5] - 1]
# Tal 16/12/2026: every other reel asks one of three questions instead of "send this" (never on reels whose burned line says "send")
ask = None; asks = caps.get('questions') or {}
if asks and posted and not posted[-1].get('ask') and q['file'] not in couple_order and 'send' not in (overlay or '').lower():
    opts = ['name' if q.get('count') == 1 else 'which', 'colour']   # "name this jellyfish" only when there is one
    ask = opts[sum(1 for x in posted if x.get('ask')) % 2]
    caption = f"{first}\n\n{asks[ask]}\n\n{follow}{site}\n\n" + ' '.join('#' + t for t in tags)
if q.get('fmt'):   # growth plan caption (19/12/2026): one invitation, the approved Tonight's Tank line or a searchable first line
    follow = caps['tank_follow'] + '\n\n'
    if q['fmt'] in ('tank', 'winner', 'cuts', 'xmas', 'tint', 'kaleido'): first = q.get('tline') or first   # cuts: Tal 20/12/2026 caption "Six moments from tonight's tank"
    overlay = caps['lines'].get(q.get('line')) if q.get('line') else None
    if q['fmt'] != 'tank':
        caption = f"{first}\n\n{follow}" + ' '.join('#' + t for t in tags); ask = None
    else:   # A for the test: today's asks around the same line
        caption = f"{first}\n\n{asks[ask] if ask else share.strip()}\n\n{follow}{site}\n\n" + ' '.join('#' + t for t in tags) if (ask or share) else caption
# Tal 19/12/2026 caption test (growth plan): A = the current caption (send/question + follow + site), B = one invitation only (first line + follow line + hashtags). Order A B B A by posted count; logged as 'ab' in posted.json
ab = q.get('ab') or 'ABBA'[n % 4]   # 22/12/2026: a queue item may fix its caption ("ab": "A" or "B") so a test changes one thing at a time
if os.environ.get('NO_AB') != '1' and ab == 'B' and follow and q['file'] not in couple_order and q.get('fmt') == 'tank':   # 19/12: the test runs only inside Tonight's Tank
    caption = f"{first}\n\n{follow}" + ' '.join('#' + t for t in tags); ask = None
else: ab = 'A'
# Tal 26/12/2026: "people react good to instructions"; three asks (send, follow, visit), each with its own three lines, rotating so none repeats
cta = None
if caps.get('cta') and not q.get('caption_exact') and q['file'] not in couple_order and q.get('fmt') not in ('choice', 'winner'):
    kinds = ['send', 'follow', 'visit']
    last = next((x.get('cta') for x in reversed(posted) if x.get('cta')), None)
    cta = kinds[(kinds.index(last['kind']) + 1) % 3] if last else 'send'
    used = sum(1 for x in posted if (x.get('cta') or {}).get('kind') == cta)
    cta_text = caps['cta'][cta][used % 3]
    sets = (caps.get('hashtag_sets_v2') or {}).get('sets')
    if sets and not q.get('tags'): tags = sets[n % len(sets)]
    caption = f"{first}\n\n{cta_text}\n\n" + ' '.join('#' + t for t in tags); ask = None
    cta = {'kind': cta, 'text': cta_text}
if q.get('caption_exact'): caption = q['caption_exact']; ask = None   # 24/12/2026 Tal: "It's snowing in the tank tonight ❄️🪼" this only
url = f"https://github.com/{REPO}/releases/download/reels/{q['file']}"
params = {'media_type': 'REELS', 'video_url': url, 'caption': caption, 'share_to_feed': 'true',
          'audio_name': caps['audio_name'], 'access_token': T}
cover = url[:-4] + '.jpg'   # the cover with the reel's line (Tal 28/11/2026: option C), when release.py made one
try: has_cover = urllib.request.urlopen(urllib.request.Request(cover, method='HEAD'), timeout=30).status == 200
except Exception: has_cover = False
# Trial reels (14/12/2026): every third reel goes to non-followers first; Instagram shares it with followers only if it does well
k_trial = int(os.environ.get('TRIAL_EVERY') or 3)   # 0 = never, 1 = every reel
trial = k_trial > 0 and n % k_trial == 1 % k_trial and not q.get('no_trial') and not q.get('caption_exact')   # 24/12: a Reel Tal times himself goes to followers too
if trial: params['trial_params'] = json.dumps({'graduation_strategy': 'SS_PERFORMANCE'})
print('trial reel' if trial else 'normal reel')
if has_cover: params['cover_url'] = cover
else: params['thumb_offset'] = str(q.get('thumb_offset', 0))
print('cover', cover if has_cover else 'none (frame at thumb_offset)')
try: c = call('POST', f'{API}/{U}/media', params)
except SystemExit as e:   # trial reels need a minimum follower count (14/12/2026: refused at 46 followers); post it as a normal reel
    if not trial or 'trial reel' not in str(e).lower(): raise
    print('trial refused (not enough followers yet): normal reel'); trial = False; params.pop('trial_params')
    c = call('POST', f'{API}/{U}/media', params)
cid = c['id']; print('container', cid, q['file'], 'line:', overlay)
for i in range(60):
    st = call('GET', f'{API}/{cid}?' + urllib.parse.urlencode({'fields': 'status_code,status', 'access_token': T}))
    if st.get('status_code') == 'FINISHED': break
    if st.get('status_code') in ('ERROR', 'EXPIRED'): raise SystemExit(f'processing failed: {st}')
    time.sleep(10)
else: raise SystemExit(f'processing timed out: {st}')
print('processed'); print('caption:\n' + caption)
if DRY: print('DRY_RUN: not published'); sys.exit(0)
pub = call('POST', f'{API}/{U}/media_publish', {'creation_id': cid, 'access_token': T})
link = call('GET', f"{API}/{pub['id']}?" + urllib.parse.urlencode({'fields': 'permalink', 'access_token': T})).get('permalink')
posted.append({**({'claims': q['claims']} if q.get('claims') else {}), 'file': q['file'], 'media_id': pub['id'], 'permalink': link, 'at': time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime()), 'caption': caption, 'overlay': overlay, 'trial': trial, 'ask': ask, 'cta': cta, 'ab': ab, 'fmt': q.get('fmt'), 'slot': slot})
json.dump(posted, open(os.path.join(here, 'posted.json'), 'w'), indent=1)
left = len(todo) - 1
print('published', link, '|', left, 'reels left')
open(os.path.join(here, '.left'), 'w').write(str(left))
