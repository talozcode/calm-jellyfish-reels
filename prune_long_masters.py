"""Delete the Mac copy of a long video once it is on YouTube (Tal 01/12/2026: "yes, delete what we already upload").
A master folder in media/long-videos is cleared when yt_long.json (pulled from GitHub) has an entry with its release name.
Only the video files (.mkv/.webm/.mp4) go; the folder stays with a DELETED.txt note. Run by long_nightly.sh before each recording."""
import json, os, glob, datetime
M = os.path.expanduser('~/Projects/jellyfish-aquarium/media/long-videos')
done = {e['release']: e['id'] for e in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'yt_long.json'))) if e.get('release')}
for rel, vid in done.items():
    files = [f for ext in ('mkv', 'webm', 'mp4') for f in glob.glob(os.path.join(M, rel, '*.' + ext))]
    if not files: continue
    gb = sum(os.path.getsize(f) for f in files) / 1e9
    for f in files: os.remove(f)
    with open(os.path.join(M, rel, 'DELETED.txt'), 'a') as n:
        n.write(f"{datetime.date.today():%d/%m/%Y}: video files deleted ({gb:.1f} GB), on YouTube as {vid}; parts on GitHub release {rel}.\n")
    print(f"pruned {rel} ({gb:.1f} GB), YouTube {vid}")
