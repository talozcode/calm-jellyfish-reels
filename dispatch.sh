#!/bin/bash
# Mac clock for the GitHub jobs (Tal 29/11/2026: GitHub's own schedule ran hours late). launchd runs this at the exact times:
#   dispatch.sh post.yml     00:12 and 08:12 (Bangkok)      dispatch.sh stories.yml   00:42, 04:42 ... 20:42
# The jobs still run on GitHub, so nothing posts from the Mac itself; GitHub's schedule stays as the backup, and the slot rule
# in post.py / the gap rule in story.py skip a late backup run.
# 23/12/2026: with the lid closed the Mac runs this in a short wake BEFORE the network is up (curl answers 000), and there was no
# second try, so the 08:12 Reel did not start (twelve 000 lines in logs/dispatch.log from 18/12 to 23/12). Now: the Mac is held awake
# while this runs, and it tries again every 30 s for about 12 minutes until GitHub answers 204. A double start is harmless: each
# workflow has a concurrency group and post.py posts one Reel per slot.
[ -z "$CJ_HELD" ] && exec env CJ_HELD=1 /usr/bin/caffeinate -i /bin/bash "$0" "$@"
. "$HOME/.config/claude-vault/reference_talozcode_github_pat.env"
log="$(dirname "$0")/logs/dispatch.log"
for try in $(seq 1 24); do
  code=$(curl -s -m 20 -o /dev/null -w '%{http_code}' -X POST -H "Authorization: Bearer $GITHUB_PAT_TALOZCODE" -H "Accept: application/vnd.github+json" \
    "https://api.github.com/repos/talozcode/calm-jellyfish-reels/actions/workflows/$1/dispatches" -d '{"ref":"main"}')
  echo "$(date '+%F %T') $1 $code$([ $try -gt 1 ] && echo " (try $try)")" >> "$log"
  [ "$code" = 204 ] && exit 0
  sleep 30
done
echo "$(date '+%F %T') $1 GAVE UP after 24 tries" >> "$log"
exit 1
