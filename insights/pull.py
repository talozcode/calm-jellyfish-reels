"""Pull Insights for every reel of @calm_jellyfish into insights/reels-<date>.json and print a ranking.
Env: IG_INSIGHTS_TOKEN, IG_USER_ID (from ~/.config/claude-vault/calmjellyfish-instagram.env)."""
import os, json, datetime, urllib.request, urllib.parse
T, U, API = os.environ['IG_INSIGHTS_TOKEN'], os.environ['IG_USER_ID'], 'https://graph.facebook.com/v24.0'
def g(path, **p):
    p['access_token'] = T
    try: return json.load(urllib.request.urlopen(f"{API}/{path}?" + urllib.parse.urlencode(p), timeout=60))
    except urllib.error.HTTPError as e: return {'error': e.read().decode()[:200]}
media, url = [], f'{U}/media'; params = dict(fields='id,timestamp,like_count,comments_count,permalink,caption,media_product_type', limit=50)
r = g(url, **params)
while r.get('data'):
    media += r['data']; nxt = r.get('paging', {}).get('next')
    r = json.load(urllib.request.urlopen(nxt, timeout=60)) if nxt else {}
rows = []
for m in media:
    i = g(f"{m['id']}/insights", metric='reach,shares,saved,views,total_interactions,ig_reels_avg_watch_time,ig_reels_video_view_total_time')
    v = {x['name']: x['values'][0]['value'] for x in i.get('data', [])}
    rows.append({**m, **v})
d = datetime.date.today().isoformat(); json.dump(rows, open(os.path.join(os.path.dirname(__file__), f'reels-{d}.json'), 'w'), indent=1)
print(len(rows), 'reels saved')
