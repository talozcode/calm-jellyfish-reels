#!/bin/bash
# Make one long video (Mac part): record the aquarium in real time, split into parts under GitHub's 2 GB limit, put them on a
# release, start long.yml on GitHub (which joins, upscales and uploads). usage: bash long_make.sh [seconds] [hours label] [length words]
set -euo pipefail
SECS=${1:-3600}; HOURS=${2:-1 Hour}; LENGTH=${3:-one hour}; PRIVACY=${4:-public}
HERE=$(cd "$(dirname "$0")" && pwd); AQ=~/Projects/jellyfish-aquarium
TAG=long-$(date +%Y%m%d-%H%M); DIR=$AQ/media/long-videos/$TAG; mkdir -p "$DIR"
PW=~/.npm/_npx/705bc6b22212b352/node_modules/playwright-core
SETUP='{"light":100,"size":100,"speed":100,"count":10,"quality":"auto"}'
echo "recording $SECS s into $DIR"
OUT="$DIR/recording.webm" SECONDS=$((SECS + 15)) SETUP="$SETUP" caffeinate -is node "$AQ/reels/record_long.mjs" "$PW"
ffmpeg -loglevel error -y -i "$DIR/recording.webm" -c copy -f segment -segment_time 1500 -reset_timestamps 1 "$DIR/part-%02d.webm"
ls -la "$DIR"
GHTOK=$(git -C "$HERE" remote get-url origin | sed -E 's#https://([^@]*)@.*#\1#; s#^[^:]*:##')
API=https://api.github.com/repos/talozcode/calm-jellyfish-reels
RID=$(curl -s -X POST -H "Authorization: Bearer $GHTOK" $API/releases -d "{\"tag_name\":\"$TAG\",\"name\":\"$TAG\",\"body\":\"Long video parts (recorded on the Mac)\",\"prerelease\":true}" | python3 -c "import json,sys;print(json.load(sys.stdin)['id'])")
for f in "$DIR"/part-*.webm; do
  curl -s -o /dev/null -w "upload $(basename $f) %{http_code}\n" -X POST -H "Authorization: Bearer $GHTOK" -H "Content-Type: video/webm" --data-binary @"$f" \
    "https://uploads.github.com/repos/talozcode/calm-jellyfish-reels/releases/$RID/assets?name=$(basename $f)"
done
curl -s -o /dev/null -w "dispatch %{http_code}\n" -X POST -H "Authorization: Bearer $GHTOK" $API/actions/workflows/long.yml/dispatches \
  -d "{\"ref\":\"main\",\"inputs\":{\"tag\":\"$TAG\",\"seconds\":\"$SECS\",\"hours\":\"$HOURS\",\"length\":\"$LENGTH\",\"privacy\":\"$PRIVACY\"}}"
echo "done: $TAG"
