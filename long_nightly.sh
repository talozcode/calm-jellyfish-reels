#!/bin/bash
export PATH="/opt/homebrew/bin:$PATH"
# Nightly long video (Tal 29/11/2026: "schedule it at night"), started by launchd every night at 01:30 Bangkok
# (Tal 01/12/2026: "lets do 1 daily for now"; was Mon/Wed/Fri).
# Each night gets the next setup and title in turn, and publishes the same day at 14:00 UTC (21:00 Bangkok, morning in the Americas,
# afternoon in Europe). Skips the night if the Mac is on battery (an hour of recording would drain it).
cd "$(dirname "$0")"
ls ~/Library/LaunchAgents/com.calmjellyfish.replace-*.plist ~/Library/LaunchAgents/com.calmjellyfish.changing-lights.plist >/dev/null 2>&1 && { echo "$(date) a one-off recording is still scheduled: skipped"; exit 0; }
pmset -g batt | grep -q "AC Power" || { echo "$(date) on battery: skipped"; exit 0; }
git pull -q --rebase 2>/dev/null
python3 prune_long_masters.py   # Tal 01/12: delete Mac copies of videos already on YouTube
N=$(python3 -c "import json;print(len(json.load(open('yt_long.json'))))" 2>/dev/null || echo 0)
# 02/12/2026 (Tal: "single color. yellow or blue ... make it random"): every nightly video is ONE light colour, blue or amber (yellow),
# with a random music style and a random scene (few big jellyfish ... many small). Never the same colour+music twice in a row.
# The title variant follows the music (glow: original title, piano 5, strings 6, shore 7 "piano and strings", breath 8 "deep sleep").
# The colour-changing look stays a rare special (its own video), not part of the rotation.
CHOICE=$(python3 - <<'PYEOF'
import json, random, os
tints = ['blue', 'amber']; music = {'glow': 0, 'piano': 5, 'strings': 6, 'shore': 7, 'breath': 8}
scenes = [(10, 100, 100), (6, 125, 80), (14, 80, 100), (3, 145, 70), (8, 110, 90)]   # count, size, speed
state = 'logs/nightly-last.json'; last = json.load(open(state)) if os.path.exists(state) else {}
while True:
    t = random.choice(tints); m = random.choice(list(music)); sc = random.choice(scenes)
    if (t, m) != (last.get('t'), last.get('m')): break
json.dump({'t': t, 'm': m}, open(state, 'w'))
print(json.dumps({'light': random.choice([90, 100, 110, 120]), 'size': sc[1], 'speed': sc[2], 'count': sc[0], 'quality': 'auto', 'tint': t, 'musicStyle': m}) + '|' + str(music[m]))
PYEOF
)
SETUP=${CHOICE%|*}; VARIANT=${CHOICE#*|}; export SETUP VARIANT
export PUBLISH_AT=$(date -u -v+1d +%Y-%m-%dT14:00:00Z)
# skip if another long video already goes public that day (one a day)
python3 -c "import json,sys,datetime as d;t=d.datetime.fromisoformat('$PUBLISH_AT'.replace('Z','+00:00'));sys.exit(any(e.get('publish_at') and abs((d.datetime.fromisoformat(e['publish_at'].replace('Z','+00:00'))-t).total_seconds())<12*3600 for e in json.load(open('yt_long.json')) if not e.get('withdrawn')))" || { echo "$(date) another video publishes near $PUBLISH_AT: skipped"; exit 0; }
exec bash ./long_video.sh
