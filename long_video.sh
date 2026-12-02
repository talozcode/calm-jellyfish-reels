#!/bin/bash
# One long video, Mac part (replaces long_make.sh): record the aquarium in real time, split into parts under GitHub's 2 GB limit,
# put them on a release, start long.yml on GitHub (join, upscale 1440p, SEO, upload, optional scheduled publish).
# env: SECS (3600) HOURS ("1 Hour") LENGTH ("one hour") PRIVACY (public) PUBLISH_AT (UTC ISO or empty) VARIANT (title no.) SETUP (json)
# Only one recording at a time: a lock folder; if another recording holds it, this one waits up to 6 hours, then gives up.
set -euo pipefail
SECS=${SECS:-3600}; HOURS=${HOURS:-1 Hour}; LENGTH=${LENGTH:-one hour}; PRIVACY=${PRIVACY:-public}; PUBLISH_AT=${PUBLISH_AT:-}; VARIANT=${VARIANT:-0}
SETUP=${SETUP:-'{"light":100,"size":100,"speed":100,"count":10,"quality":"auto"}'}
HERE=$(cd "$(dirname "$0")" && pwd); AQ=~/Projects/jellyfish-aquarium; LOCK=/tmp/calm-jellyfish-recording.lock
for i in $(seq 1 720); do mkdir "$LOCK" 2>/dev/null && break; [ "$i" = 720 ] && { echo "another recording is still running; giving up"; exit 1; }; sleep 30; done
trap 'rmdir "$LOCK"' EXIT
TAG=long-$(date +%Y%m%d-%H%M); DIR=$AQ/media/long-videos/$TAG; mkdir -p "$DIR"
PW=~/.npm/_npx/705bc6b22212b352/node_modules/playwright-core
echo "$(date) recording $SECS s, setup $SETUP, variant $VARIANT, publish ${PUBLISH_AT:-now} -> $DIR"
# 30/11/2026 (Tal: "the youtube video is quite low quality"): frame by frame at 2560x1440, 60 fps, hardware H.264 (record_fixed.mjs);
# the music is recorded in real time from the same page; joined here with frame n at n/60 s, then split under GitHub's 2 GB.
# WebCodecs: the aquarium waits while the encoder is busy, so no frame is ever dropped (30/11: the MediaRecorder test dropped 4% = jumps)
if [ -n "${PARTS_FROM:-}" ]; then   # re-send already made parts (01/12: the repaired piano hour) instead of recording
  cp -l "$PARTS_FROM"/part-*.mkv "$DIR"/   # hard links: no extra disk
else
OUT_V="$DIR/video.h264" OUT_A="$DIR/audio.webm" SECONDS=$((SECS + 10)) W=2560 H=1440 VBR=24000000 SETUP="$SETUP" caffeinate -is node "$AQ/reels/record_fixed.mjs" "$PW"
# 01/12/2026: MediaRecorder's WebM music timestamps wrap every 65.5 s, so copying it piled all the music at the end of the hour
# (GitHub then made a 2252-frame file; YouTube stuck at "0% uploaded"). The music is now decoded and every sample gets its true
# time (asetpts=N/SR/TB), then encoded to Opus.
ffmpeg -loglevel error -y -i "$DIR/audio.webm" -af "asetpts=N/SR/TB" -c:a libopus -b:a 192k "$DIR/audio.mka"
# 02/12: picture first on its own (raw H.264 gets its times here), then joined with the music; joining raw H.264 and music in one
# step still left the music at the end (the 01/12 fix alone failed on three recordings; this is the way the repair tool does it)
ffmpeg -loglevel error -y -fflags +genpts -f h264 -framerate 60 -i "$DIR/video.h264" -map 0:v -c copy -bsf:v "setts=ts=N/(60*TB)" "$DIR/video.mkv"
ffmpeg -loglevel error -y -i "$DIR/video.mkv" -i "$DIR/audio.mka" -map 0:v -map 1:a -c copy "$DIR/recording.mkv" && rm -f "$DIR/video.h264" "$DIR/video.mkv" "$DIR/audio.webm" "$DIR/audio.mka"
ffmpeg -loglevel error -y -i "$DIR/recording.mkv" -c copy -f segment -segment_time 420 -reset_timestamps 1 "$DIR/part-%02d.mkv"
fi
# every part must carry music spread through it (about 50 packets a second); stop before anything is sent if not
for f in "$DIR"/part-*.mkv; do
  d=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$f"); n=$(ffprobe -v error -select_streams a -show_entries packet=pts_time -of csv "$f" | wc -l | tr -d ' ')
  python3 -c "import sys; sys.exit(0 if $n >= 40*$d else 1)" || { echo "$(date) $(basename $f): only $n music packets in $d s: stopped"; exit 1; }
done
GHTOK=$(git -C "$HERE" remote get-url origin | sed -E 's#https://([^@]*)@.*#\1#; s#^[^:]*:##')
API=https://api.github.com/repos/talozcode/calm-jellyfish-reels
RID=$(curl -s -X POST -H "Authorization: Bearer $GHTOK" $API/releases -d "{\"tag_name\":\"$TAG\",\"name\":\"$TAG\",\"body\":\"Long video parts (recorded on the Mac)\",\"prerelease\":true}" | python3 -c "import json,sys;print(json.load(sys.stdin)['id'])")
UPLOADS=""
for f in "$DIR"/part-*.mkv; do
  for try in 1 2 3; do
    code=$(curl -s -o /dev/null -w "%{http_code}" -X POST -H "Authorization: Bearer $GHTOK" -H "Content-Type: video/x-matroska" -T "$f" \
      "https://uploads.github.com/repos/talozcode/calm-jellyfish-reels/releases/$RID/assets?name=$(basename $f)")
    echo "upload $(basename $f) $code"; [ "$code" = 201 ] && { UPLOADS="$UPLOADS
$(basename $f) 201"; break; }; sleep 30
  done
done
# Tal 30/11/2026: delete the full-length duplicate once every part is on the release (the parts are the master)
[ "$(grep -c ' 201$' <<< "$UPLOADS")" = "$(ls "$DIR"/part-*.mkv | wc -l | tr -d ' ')" ] && rm -f "$DIR/recording.mkv" && echo "duplicate recording.mkv removed"
curl -s -o /dev/null -w "dispatch %{http_code}\n" -X POST -H "Authorization: Bearer $GHTOK" $API/actions/workflows/long.yml/dispatches \
  -d "{\"ref\":\"main\",\"inputs\":{\"tag\":\"$TAG\",\"seconds\":\"$SECS\",\"hours\":\"$HOURS\",\"length\":\"$LENGTH\",\"privacy\":\"$PRIVACY\",\"publish_at\":\"$PUBLISH_AT\",\"variant\":\"$VARIANT\"}}"
echo "$(date) done: $TAG"
