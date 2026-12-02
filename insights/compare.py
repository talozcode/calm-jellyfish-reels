"""Hook test (started 02/12/2026): short 18 s close-up reels (hook-NNN) vs the 60 s reels posted in the same days.
usage: python3 insights/pull.py && python3 insights/compare.py   (needs IG_INSIGHTS_TOKEN, IG_USER_ID; run from the poster repo)"""
import json, glob, os, statistics as st
here = os.path.dirname(os.path.abspath(__file__)); root = os.path.dirname(here)
rows = json.load(open(sorted(glob.glob(os.path.join(here, 'reels-*.json')))[-1]))
posted = {p.get('media_id'): p for p in json.load(open(os.path.join(root, 'posted.json')))}
groups = {'hook (18 s)': [], 'other, same days': []}; first = min((p['at'] for p in posted.values() if p['file'].startswith('hook-')), default=None)
for r in rows:
    p = posted.get(r['id']);
    if not p: continue
    if p['file'].startswith('hook-'): groups['hook (18 s)'].append(r)
    elif first and p['at'] >= first: groups['other, same days'].append(r)
for k, v in groups.items():
    if not v: print(k, 'none yet'); continue
    m = lambda f: st.mean(x.get(f, 0) or 0 for x in v)
    print(f"{k:18} n={len(v):2} reach {m('reach'):.0f} views {m('views'):.0f} shares {m('shares'):.2f} saves {m('saved'):.2f} likes {m('like_count'):.1f} watch {m('ig_reels_avg_watch_time')/1000:.1f}s")
