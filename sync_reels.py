"""Mac only: copy finished reels from the render folder into reels/, then wait (up to WAIT minutes) until the next reel
in the queue is there. A reel counts as finished once make_bank.py has written it to bank.json."""
import json, os, shutil, sys, time
here = os.path.dirname(os.path.abspath(__file__))
srcs = [os.path.expanduser('~/Projects/jellyfish-aquarium/media/' + b) for b in ('2026-11-28-reels', '2026-11-28-reels-60s')]
wait = int(sys.argv[1]) if len(sys.argv) > 1 else 90
queue = json.load(open(os.path.join(here, 'queue.json')))
posted = {p['file'] for p in (json.load(open(os.path.join(here, 'posted.json'))) if os.path.exists(os.path.join(here, 'posted.json')) else [])}
nxt = next((q['file'] for q in queue if q['file'] not in posted), None)
for m in range(wait + 1):
    for src in srcs:
      bank = json.load(open(os.path.join(src, 'bank.json'))) if os.path.exists(os.path.join(src, 'bank.json')) else {}
      for q in queue:
        f = q['file']; d = os.path.join(here, 'reels', f)
        if not os.path.exists(d) and f[:-4] in bank and os.path.exists(os.path.join(src, f)): shutil.copy2(os.path.join(src, f), d); print('copied', f)
    if nxt is None or os.path.exists(os.path.join(here, 'reels', nxt)): sys.exit(0)
    if m == 0: print('waiting for', nxt)
    time.sleep(60)
sys.exit(f'{nxt} not rendered after {wait} min')
