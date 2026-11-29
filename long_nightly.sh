#!/bin/bash
# Nightly long video (Tal 29/11/2026: "schedule it at night"), started by launchd on Mon, Wed and Fri at 01:30 Bangkok.
# Each night gets the next setup and title in turn, and publishes the same day at 14:00 UTC (21:00 Bangkok, morning in the Americas,
# afternoon in Europe). Skips the night if the Mac is on battery (an hour of recording would drain it).
cd "$(dirname "$0")"
pmset -g batt | grep -q "AC Power" || { echo "$(date) on battery: skipped"; exit 0; }
git pull -q --rebase 2>/dev/null
N=$(python3 -c "import json;print(len(json.load(open('yt_long.json'))))" 2>/dev/null || echo 0)
SETUPS=('{"light":100,"size":100,"speed":100,"count":10,"quality":"auto"}' '{"light":90,"size":125,"speed":80,"count":6,"quality":"auto"}'
        '{"light":110,"size":80,"speed":100,"count":14,"quality":"auto"}' '{"light":120,"size":145,"speed":70,"count":3,"quality":"auto"}')
export SETUP=${SETUPS[$((N % 4))]} VARIANT=$((N % 4)) PUBLISH_AT=$(date -u +%Y-%m-%dT14:00:00Z)
exec bash ./long_video.sh
