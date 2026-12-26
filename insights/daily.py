"""Daily account numbers for the Meta One trial and the growth plan (Tal 26/12/2026: "see what we can gain from it").
One row a day into ~/Projects/jellyfish-aquarium/media/2026-12-19-growth-plan/daily.csv: followers, following, posts, and the LAST 7 DAYS (rolling) of
reach, profile visits, website link taps (bio link and, once added, links in Reels count here), accounts engaged. Rolling totals compare directly with the 26/12 baseline (reach 5578, visits 270, link taps 1); a row per date, the later run replaces the earlier.
Token: IG_INSIGHTS_TOKEN (vault, falls back to IG_ACCESS_TOKEN). usage: python3 insights/daily.py"""
import os, json, time, csv, urllib.request, urllib.parse
for l in open(os.path.expanduser('~/.config/claude-vault/calmjellyfish-instagram.env')):
    l = l.strip()
    if l and not l.startswith('#') and '=' in l:
        k, v = l.replace('export ', '').split('=', 1); os.environ.setdefault(k, v.strip('"\''))
T = os.environ.get('IG_INSIGHTS_TOKEN') or os.environ['IG_ACCESS_TOKEN']; U = os.environ['IG_USER_ID']
def g(path, **q):
    q['access_token'] = T
    try: return json.load(urllib.request.urlopen('https://graph.facebook.com/v21.0/' + path + '?' + urllib.parse.urlencode(q), timeout=30))
    except Exception as e: return {'error': str(e)}
acc = g(U, fields='followers_count,follows_count,media_count')
now = int(time.time()); row = {'date': time.strftime('%Y-%m-%d'), 'followers': acc.get('followers_count'), 'following': acc.get('follows_count'), 'posts': acc.get('media_count')}
for m in ('reach', 'profile_views', 'website_clicks', 'accounts_engaged'):
    d = g(U + '/insights', metric=m, period='day', metric_type='total_value', since=now - 7 * 86400, until=now)
    try: row[m + '_7d'] = d['data'][0]['total_value']['value']
    except Exception: row[m + '_7d'] = ''
path = os.path.expanduser('~/Projects/jellyfish-aquarium/media/2026-12-19-growth-plan/daily.csv'); cols = list(row)
rows = list(csv.DictReader(open(path))) if os.path.exists(path) else []
rows = [r for r in rows if r['date'] != row['date']] + [row]
w = csv.DictWriter(open(path, 'w', newline=''), fieldnames=cols); w.writeheader(); w.writerows(rows)
print(row)
