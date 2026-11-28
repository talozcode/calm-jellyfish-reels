#!/bin/bash
# Mac runner (until GitHub Actions has budget): post N reels (default 1), GAP minutes apart, then save the log to GitHub.
# usage: run_mac.sh [N] [GAP]   (launchd runs it daily with no arguments)
set -u
cd "$(dirname "$0")"
N=${1:-1}; GAP=${2:-15}
[ "$N" -gt 1 ] && export MIN_GAP_HOURS=2   # an extra run Tal asked for; the daily single post keeps the 12 h rule
. "$HOME/.config/claude-vault/reference_talozcode_github_pat.env"; export GITHUB_PAT_TALOZCODE
set -a; . "$HOME/.config/claude-vault/calmjellyfish-instagram.env"; set +a
for i in $(seq 1 "$N"); do
  echo "=== $(date '+%F %T') post $i of $N"
  git pull -q --rebase 2>&1 | tail -1   # GitHub may have posted too
  /usr/bin/python3 sync_reels.py 90 || { echo "no reel ready"; exit 1; }
  /usr/bin/python3 post.py || { echo "post failed"; /usr/bin/osascript -e 'display notification "Reel post failed, see calm-jellyfish-reels/logs" with title "Calm Jellyfish"' ; exit 1; }
  git add posted.json && git commit -qm "posted $(date -u +%F)" >/dev/null && git push -q 2>&1 | tail -1
  /usr/bin/python3 release.py delete-posted   # Tal 28/11/2026: no need to keep a video once it is posted
  [ "$i" -lt "$N" ] && sleep $((GAP * 60))
done
git push -q 2>&1 | tail -1
