# calm-jellyfish-reels
Posts one reel a day to Instagram **@calm_jellyfish** (calmjellyfish.com). Tal does not touch it.
- `.github/workflows/post.yml`: daily at 23:30 UTC runs `post.py`, logs to `posted.json`; "Run workflow" with dry run uploads without publishing.
- `reels/`: the bank, rendered from the live aquarium on Tal's Mac (`~/Projects/jellyfish-aquarium/reels/make_bank.py`; cloud runners have no GPU).
- `queue.json`: posting order, kind (closeup/tank) and cover frame (ms). `captions.json`: the approved wording (Tal approves wording).
- Secrets: IG_ACCESS_TOKEN (system-user token, never expires), IG_USER_ID. Source: ~/.config/claude-vault/calmjellyfish-instagram.env.
- An issue opens when 7 reels are left; a failed run emails the repo owner.

## 28/11/2026 changes
- Reels are 1 minute from post 9 (Tal). Bank: ~/Projects/jellyfish-aquarium/media/2026-11-28-reels-60s (reel-031 on).
- On-screen line over seconds 0.3 to 5 of each 1 minute reel, rotating through captions.json "overlays" (lines 1 to 3 approved by Tal,
  4 to 8 added on his "add some few more"). Pictures in overlays/, made by make_overlays.py (Mac, Pillow, Iowan Old Style).
  post.py burns the picture in with ffmpeg at post time (needs ffmpeg; GitHub's ubuntu runner has it).
- Mac launchd job runs under caffeinate -is so the Mac stays awake while posting. If the Mac is ASLEEP at 00:30 Bangkok the post goes
  out when it wakes; if it is SHUT DOWN the day is skipped (no double post later). GitHub Actions removes the Mac from the loop.
