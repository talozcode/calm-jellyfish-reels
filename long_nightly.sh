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
# 30/11 (Tal: "new video should be with mixed lights"): each setup has its own light colour (v42's Light colour setting)
SETUPS=('{"light":100,"size":100,"speed":100,"count":10,"quality":"auto","tint":"natural","musicStyle":"glow"}' '{"light":90,"size":125,"speed":80,"count":6,"quality":"auto","tint":"blue","musicStyle":"piano"}'
        '{"light":110,"size":80,"speed":100,"count":14,"quality":"auto","tint":"amber","musicStyle":"strings"}' '{"light":120,"size":145,"speed":70,"count":3,"quality":"auto","tint":"cycle","musicStyle":"shore"}')
VARIANTS=(0 5 6 7)   # 30/11: each setup's title names its music (glow: original title; piano, strings, piano and strings)
export SETUP=${SETUPS[$((N % 4))]} VARIANT=${VARIANTS[$((N % 4))]} PUBLISH_AT=$(date -u -v+1d +%Y-%m-%dT14:00:00Z)
# skip if another long video already goes public that day (one a day)
python3 -c "import json,sys,datetime as d;t=d.datetime.fromisoformat('$PUBLISH_AT'.replace('Z','+00:00'));sys.exit(any(e.get('publish_at') and abs((d.datetime.fromisoformat(e['publish_at'].replace('Z','+00:00'))-t).total_seconds())<12*3600 for e in json.load(open('yt_long.json')) if not e.get('withdrawn')))" || { echo "$(date) another video publishes near $PUBLISH_AT: skipped"; exit 0; }
exec bash ./long_video.sh
