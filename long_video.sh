#!/bin/bash
# One long video, Mac part (replaces long_make.sh): record the aquarium in real time, split into parts under GitHub's 2 GB limit,
# put them on a release, start long.yml on GitHub (join, upscale 1440p, SEO, upload, optional scheduled publish).
# env: SECS (3600) HOURS ("1 Hour") LENGTH ("one hour") PRIVACY (public) PUBLISH_AT (UTC ISO or empty) VARIANT (title no.) SETUP (json)
# Only one recording at a time: a lock folder; if another recording holds it, this one waits up to 3 hours, then gives up.
set -euo pipefail
SECS=${SECS:-3600}; HOURS=${HOURS:-1 Hour}; LENGTH=${LENGTH:-one hour}; PRIVACY=${PRIVACY:-public}; PUBLISH_AT=${PUBLISH_AT:-}; VARIANT=${VARIANT:-0}
SETUP=${SETUP:-'{"light":100,"size":100,"speed":100,"count":10,"quality":"auto"}'}
HERE=$(cd "$(dirname "$0")" && pwd); AQ=~/Projects/jellyfish-aquarium; LOCK=/tmp/calm-jellyfish-recording.lock
for i in $(seq 1 360); do mkdir "$LOCK" 2>/dev/null && break; [ "$i" = 360 ] && { echo "another recording is still running; giving up"; exit 1; }; sleep 30; done
trap 'rmdir "$LOCK"' EXIT
TAG=long-$(date +%Y%m%d-%H%M); DIR=$AQ/media/long-videos/$TAG; mkdir -p "$DIR"
PW=~/.npm/_npx/705bc6b22212b352/node_modules/playwright-core
echo "$(date) recording $SECS s, setup $SETUP, variant $VARIANT, publish ${PUBLISH_AT:-now} -> $DIR"
OUT="$DIR/recording.webm" SECONDS=$((SECS + 15)) SETUP="$SETUP" caffeinate -is node "$AQ/reels/record_long.mjs" "$PW"
ffmpeg -loglevel error -y -i "$DIR/recording.webm" -c copy -f segment -segment_time 900 -reset_timestamps 1 "$DIR/part-%02d.webm"
GHTOK=$(git -C "$HERE" remote get-url origin | sed -E 's#https://([^@]*)@.*#\1#; s#^[^:]*:##')
API=https://api.github.com/repos/talozcode/calm-jellyfish-reels
RID=$(curl -s -X POST -H "Authorization: Bearer $GHTOK" $API/releases -d "{\"tag_name\":\"$TAG\",\"name\":\"$TAG\",\"body\":\"Long video parts (recorded on the Mac)\",\"prerelease\":true}" | python3 -c "import json,sys;print(json.load(sys.stdin)['id'])")
UPLOADS=""
for f in "$DIR"/part-*.webm; do
  for try in 1 2 3; do
    code=$(curl -s -o /dev/null -w "%{http_code}" -X POST -H "Authorization: Bearer $GHTOK" -H "Content-Type: video/webm" -T "$f" \
      "https://uploads.github.com/repos/talozcode/calm-jellyfish-reels/releases/$RID/assets?name=$(basename $f)")
    echo "upload $(basename $f) $code"; [ "$code" = 201 ] && { UPLOADS="$UPLOADS
$(basename $f) 201"; break; }; sleep 30
  done
done
# Tal 30/11/2026: delete the full-length duplicate once every part is on the release (the parts are the master)
[ "$(grep -c ' 201$' <<< "$UPLOADS")" = "$(ls "$DIR"/part-*.webm | wc -l | tr -d ' ')" ] && rm -f "$DIR/recording.webm" && echo "duplicate recording.webm removed"
curl -s -o /dev/null -w "dispatch %{http_code}\n" -X POST -H "Authorization: Bearer $GHTOK" $API/actions/workflows/long.yml/dispatches \
  -d "{\"ref\":\"main\",\"inputs\":{\"tag\":\"$TAG\",\"seconds\":\"$SECS\",\"hours\":\"$HOURS\",\"length\":\"$LENGTH\",\"privacy\":\"$PRIVACY\",\"publish_at\":\"$PUBLISH_AT\",\"variant\":\"$VARIANT\"}}"
echo "$(date) done: $TAG"
