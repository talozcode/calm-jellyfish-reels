"""Watchdog (Tal 30/11/2026: "you should have a task to make sure all was posted in the time its supposed to").
Runs every hour on GitHub (watchdog.yml), so it works with the Mac off. Checks, from the repo logs and GitHub/YouTube:
  reels every 2 h, stories every 4 h, Shorts at 11/17/23 UTC, long videos public on time with their question comment,
  and failed runs of the posting workflows in the last 3 h.
If reels or stories are late it starts that workflow once. Any problem goes into ONE open GitHub issue labelled
"watchdog" (GitHub emails Tal); the issue is closed by the first all-clear check."""
import datetime as dt, json, os, urllib.error, urllib.parse, urllib.request
here = os.path.dirname(os.path.abspath(__file__))
REPO = os.environ.get('REPO', 'talozcode/calm-jellyfish-reels'); GH = os.environ.get('GH_TOKEN', '')
now = dt.datetime.now(dt.timezone.utc)
def gh(path, data=None, method=None):
    r = urllib.request.Request(f'https://api.github.com/repos/{REPO}/{path}', json.dumps(data).encode() if data is not None else None,
        {'Authorization': 'Bearer ' + GH, 'Accept': 'application/vnd.github+json'}, method=method)
    with urllib.request.urlopen(r, timeout=30) as f: b = f.read(); return json.loads(b) if b else {}
def at(s): return dt.datetime.strptime(s, '%Y-%m-%d %H:%M UTC').replace(tzinfo=dt.timezone.utc)
def load(n): return json.load(open(os.path.join(here, n)))
def ago(t): return f'{(now - t).total_seconds() / 3600:.1f} h ago'
problems, actions = [], []
running = {r['path'].split('/')[-1] for r in gh('actions/runs?per_page=20')['workflow_runs'] if r['status'] != 'completed'}

for name, log, hours, wf in [('Reel', 'posted.json', 4.75, 'post.yml'), ('Story', 'storied.json', 4.75, 'stories.yml')]:
    last = at(load(log)[-1]['at'])
    if now - last > dt.timedelta(hours=hours):
        problems.append(f'{name}s late: last one {ago(last)} (should be every {round(hours - 0.75)} h).')
        if wf in running: actions.append(f'{wf} is already running.')
        elif os.environ.get('DRY') != '1':
            try: gh(f'actions/workflows/{wf}/dispatches', {'ref': 'main'}, 'POST'); actions.append(f'Started {wf} once.')
            except urllib.error.HTTPError as e: actions.append(f'Could not start {wf}: {e.code}.')

# Shorts: the newest 11/17/23 UTC slot that ended more than 90 minutes ago must have a Short from within 40 minutes before it
YT_HOURS = [int(h) for h in os.environ.get('YT_HOURS', '1,5,9,13,17,21').split(',')]   # same slots as post.yml
slots = [now.replace(hour=h, minute=12, second=0, microsecond=0) - dt.timedelta(days=d) for d in (0, 1) for h in YT_HOURS]
slot = max(s for s in slots if s < now - dt.timedelta(minutes=90))   # reported for one slot only: a missed Short is not retried
shorts = load('yt_posted.json'); last_short = at(shorts[-1]['at']) if shorts else None
if not last_short or last_short < slot - dt.timedelta(minutes=40):
    problems.append(f"YouTube Short missing for the {slot:%H:%M} UTC slot ({slot + dt.timedelta(hours=7):%d/%m %H:%M} Bangkok); last Short "
                    + (ago(last_short) if last_short else 'never') + '. It posts again at the next slot.')

# Long videos: public by publish time + 1 h, question comment within 3 h of going public
yt = None
if os.environ.get('YT_REFRESH_TOKEN'):
    try:
        yt = json.load(urllib.request.urlopen('https://oauth2.googleapis.com/token', urllib.parse.urlencode({
            'client_id': os.environ['YT_CLIENT_ID'], 'client_secret': os.environ['YT_CLIENT_SECRET'],
            'refresh_token': os.environ['YT_REFRESH_TOKEN'], 'grant_type': 'refresh_token'}).encode()))['access_token']
    except Exception as e: problems.append(f'YouTube sign-in failed ({e}); uploads will fail too.')
for e in load('yt_long.json'):
    if e.get('withdrawn'): continue
    due = dt.datetime.fromisoformat(e['publish_at'].replace('Z', '+00:00')) if e.get('publish_at') else at(e['at'])
    if now < due + dt.timedelta(hours=1): continue
    if yt:
        v = json.load(urllib.request.urlopen(urllib.request.Request(
            f"https://www.googleapis.com/youtube/v3/videos?part=status&id={e['id']}", headers={'Authorization': 'Bearer ' + yt})))['items']
        st = v[0]['status']['privacyStatus'] if v else 'deleted'
        if st != 'public': problems.append(f"Long video {e['url']} should be public since {due:%d/%m %H:%M} UTC but is {st}.")
    if not e.get('comment') and now > due + dt.timedelta(hours=3):
        problems.append(f"Long video {e['url']} has no question comment yet.")

# the Mac records long videos: there should be one public or scheduled within 3.5 days either side of now
times = [dt.datetime.fromisoformat(e['publish_at'].replace('Z', '+00:00')) if e.get('publish_at') else at(e['at']) for e in load('yt_long.json') if not e.get('withdrawn')]
if not any(abs((t - now).total_seconds()) < 3.5 * 86400 for t in times):
    problems.append('No long video published or scheduled within 3.5 days: the Mac recording (Mon/Wed/Fri 01:30 Bangkok, plugged in) may not have run.')

# Instagram posting token (Tal 03/12/2026): a re-authorisation once blocked the old token and 4 posts were lost. Catch it within the hour.
if os.environ.get('IG_ACCESS_TOKEN'):
    try:
        urllib.request.urlopen(f"https://graph.facebook.com/v24.0/{os.environ['IG_USER_ID']}/content_publishing_limit?fields=quota_usage&access_token={os.environ['IG_ACCESS_TOKEN']}", timeout=30).read()
    except urllib.error.HTTPError as e:
        problems.append('Instagram posting token is rejected: ' + e.read().decode()[:200] + ' Posting will fail until a new token is put in the GitHub secret IG_ACCESS_TOKEN (and ~/.config/claude-vault/calmjellyfish-instagram.env).')
    except Exception as e: problems.append(f'Instagram token check could not run: {e}')

# Public repo and public video links (Tal 04/12/2026): the repo was switched to private and Instagram could not fetch any reel for a day.
try:
    urllib.request.urlopen(f'https://api.github.com/repos/{REPO}', timeout=30).read()   # no token on purpose: 404 when private
except urllib.error.HTTPError as e:
    if e.code == 404: problems.append(f'The GitHub repo {REPO} is no longer public, so Instagram cannot fetch the videos. Make it public again (Settings, General, Change visibility).')
except Exception as e: problems.append(f'Public repo check could not run: {e}')
done = {p['file'] for p in load('posted.json')}
nxt = [q['file'] for q in load('queue.json') if q['file'] not in done][:3]
def public(f):
    try: return urllib.request.urlopen(urllib.request.Request(f'https://github.com/{REPO}/releases/download/reels/{f}', method='HEAD'), timeout=30).status == 200
    except Exception: return False
if nxt and not any(public(f) for f in nxt): problems.append('None of the next reels (' + ', '.join(nxt) + ') can be downloaded without a login, so the next post will fail.')

# failed runs of the posting workflows in the last 3 h
for r in gh('actions/runs?per_page=30')['workflow_runs']:
    t = dt.datetime.fromisoformat(r['created_at'].replace('Z', '+00:00'))
    if r['path'].endswith(('post.yml', 'stories.yml', 'long.yml')) and r['conclusion'] == 'failure' and now - t < dt.timedelta(hours=3):
        problems.append(f"Failed run: {r['name']} at {t + dt.timedelta(hours=7):%d/%m %H:%M} Bangkok, {r['html_url']}")

print('\n'.join(problems) or 'all on time'); print('\n'.join(actions))
if os.environ.get('DRY') == '1' or not GH: raise SystemExit
open_issues = gh('issues?labels=watchdog&state=open')
stamp = f'{now + dt.timedelta(hours=7):%d/%m/%Y %H:%M} Bangkok'
if problems:
    body = f'Check at {stamp}:\n\n' + '\n'.join('- ' + p for p in problems) + ('\n\nDone automatically:\n' + '\n'.join('- ' + a for a in actions) if actions else '')
    if open_issues: gh(f"issues/{open_issues[0]['number']}/comments", {'body': body}, 'POST')
    else: gh('issues', {'title': 'Calm Jellyfish: something did not post on time', 'body': body, 'labels': ['watchdog']}, 'POST')
elif open_issues:
    gh(f"issues/{open_issues[0]['number']}/comments", {'body': f'All on time again at {stamp}. Closing.'}, 'POST')
    gh(f"issues/{open_issues[0]['number']}", {'state': 'closed'}, 'PATCH')
