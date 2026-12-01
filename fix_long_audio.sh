#!/bin/bash
# Repair a long-video master whose music timestamps wrap every 65.5 s (MediaRecorder WebM, found 01/12/2026: the music piled up at
# the end, so GitHub's 4K step made a 2252-frame file and YouTube stuck at "0% uploaded").
# Usage: fix_long_audio.sh <master dir with part-NN.mkv>. Writes fixed parts into <dir>/fixed/ (originals kept until checked).
set -euo pipefail
export PATH="/opt/homebrew/bin:$PATH"
D="$1"; cd "$D"; mkdir -p fixed; rm -f fixed/list.txt
for f in part-*.mkv; do echo "file '$PWD/$f'" >> fixed/list.txt; done
# video: copy as is; music: decode and give every sample its true time (asetpts=N/SR/TB ignores the broken timestamps)
ffmpeg -loglevel error -y -f concat -safe 0 -i fixed/list.txt -map 0:v -c:v copy fixed/video.mkv
ffmpeg -loglevel error -y -f concat -safe 0 -i fixed/list.txt -map 0:a -af "asetpts=N/SR/TB" -c:a libopus -b:a 192k fixed/audio.mka
ffmpeg -loglevel error -y -i fixed/video.mkv -i fixed/audio.mka -map 0:v -map 1:a -c copy fixed/recording.mkv
ffmpeg -loglevel error -y -i fixed/recording.mkv -c copy -f segment -segment_time 420 -reset_timestamps 1 fixed/part-%02d.mkv
rm -f fixed/video.mkv fixed/audio.mka fixed/list.txt
for f in fixed/part-*.mkv; do printf "%s v %s a %s\n" "$f" "$(ffprobe -v error -select_streams v -show_entries format=duration -of csv=p=0 $f)" "$(ffprobe -v error -select_streams a -show_entries packet=pts_time -of csv $f | wc -l | tr -d ' ')"; done
