#!/bin/bash
# Mac clock for the GitHub jobs (Tal 29/11/2026: GitHub's own schedule ran hours late). launchd runs this at the exact times:
#   dispatch.sh post.yml     every even hour at :12 (Bangkok)      dispatch.sh stories.yml   00:42, 04:42 ... 20:42
# The jobs still run on GitHub, so nothing posts from the Mac itself; GitHub's schedule stays as the backup, and the gap rule
# in post.py / story.py skips a late backup run.
. "$HOME/.config/claude-vault/reference_talozcode_github_pat.env"
code=$(curl -s -o /dev/null -w '%{http_code}' -X POST -H "Authorization: Bearer $GITHUB_PAT_TALOZCODE" -H "Accept: application/vnd.github+json" \
  "https://api.github.com/repos/talozcode/calm-jellyfish-reels/actions/workflows/$1/dispatches" -d '{"ref":"main"}')
echo "$(date '+%F %T') $1 $code" >> "$(dirname "$0")/logs/dispatch.log"
