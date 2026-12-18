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
- (superseded below: GitHub runs it now)
  out when it wakes; if it is SHUT DOWN the day is skipped (no double post later). GitHub Actions removes the Mac from the loop.

## 28/11/2026 afternoon: GitHub runs it (repo public, fresh history)
- Public repo = free Actions. Schedule: 11:30 and 17:30 UTC (2 a day, Tal). The Mac launchd job is UNLOADED: never run both.
- Videos are NOT in git. They live on the release "reels"; `python3 release.py upload` (Mac) burns each reel's line in and uploads it.
  Instagram fetches from the release link (video_url). Direct uploads over ~10 MB started failing on 28/11; the link works.
  After a post the video is removed from the release (Tal: no need to keep it). Masters stay in ~/Projects/jellyfish-aquarium/media.
- Gap rule: post.py skips if the last post was under MIN_GAP_HOURS ago (default 12, the workflow uses 5, run_mac.sh N>1 uses 2).
- Extra runs from the Mac: `nohup caffeinate -is bash run_mac.sh 5 180 &` (5 posts, 3 h apart).
- New batch: `LEN=60 BANK=2026-11-28-reels-60s python3 reels/make_bank.py FIRST LAST` in the jellyfish project, add to queue.json, `python3 release.py upload`.
- The old private repo talozcode/calm-jellyfish-reels-old keeps the first history (has personal commit emails; keep private).

## 29/11/2026: reels every 2 hours, stories every 4 hours (Tal)
- post.yml runs at :12 past every odd UTC hour (every even hour in Bangkok), MIN_GAP_HOURS 1. An issue opens at 24 reels left.
- stories.yml runs story.py at :42 past 01, 05, 09, 13, 17, 21 UTC. Order in stories.json, log in storied.json.
  make_stories.py (Mac) makes them into ~/Projects/jellyfish-aquarium/media/2026-11-29-stories/ and uploads to the release:
  the 8 wallpapers first (for a "Wallpapers" highlight, which Tal adds on his phone), then 15 s clips from the 1 minute masters.
- Hashtags: mindfulness tags in the rotation (Instagram allows 5 per post).

## 29/11/2026: YouTube @calm_jellyfish (Shorts)
- youtube_post.py uploads the reel Instagram just posted, as a Short, at 11, 17 and 23 UTC (inside post.yml, before the clean-up).
  Title = the reel's Instagram first line + #shorts; description: subscribe line, site link, 4 tags + #shorts. Log: yt_posted.json.
- Secrets YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN (from ~/.config/claude-vault/calmjellyfish-youtube.env, made by youtube_auth.py).
- Privacy: public (Tal approved the wording 29/11/2026); repo variable YT_PRIVACY overrides. Each Short is upscaled to 1440x2560 before upload (YouTube then streams 1440p at ~4.7 Mbps instead of 1080p at ~1.5).
- First test 29/11: reel-043 unlisted, https://youtube.com/shorts/IBlpnLKyK_M (not forced private by Google).
- SEO (Tal "SEO ok" 29/11): wording in yt_seo.json (rotating keyword-first titles, description, tags, 8 languages, playlists).
  youtube_seo.py applies it to the channel and to every video already up; youtube_post.py uses it for new Shorts and adds each
  to its playlist (yt_playlists.json). Channel banner/description: youtube_channel.py [banner.jpg].
- Long videos: Tal asked whether they can be made on GitHub instead of the Mac; tools/render_test.mjs + render-test.yml measure it.
- Long videos (29/11): long_video.sh (Mac records in real time, GitHub long.yml joins, upscales, uploads; PUBLISH_AT schedules,
  VARIANT picks the title, SETUP the scene; one recording at a time via /tmp/calm-jellyfish-recording.lock).
  Nightly: launchd com.calmjellyfish.long-video runs long_nightly.sh Mon/Wed/Fri 01:30 (skips on battery), publishes 14:00 UTC same day.
  Growth: Shorts link the newest public long video; the newest long video published "now" becomes the channel trailer;
  channel home has sections for the three playlists.

## 02/12/2026: hook test (Insights said viewers leave after ~3 s)
- 10 short reels `hook-301..310` (18 s, one or two big jellyfish, line at the start + "send this to someone" line at the end), made with `HOOK=1 PREFIX=hook LEN=18 BANK=2026-12-02-hook-reels python3 reels/make_bank.py 301 310` in the jellyfish project; release.py burns the lines; queue alternates old, hook, old, hook.
- Compare after ~3 days of posts: `python3 insights/pull.py && python3 insights/compare.py` (IG_INSIGHTS_TOKEN from the vault). 15 s reels earlier beat 60 s on reach, shares, saves.

## 16/12/2026: questions in captions (Tal: "use all three questions")
Every other reel asks "name this jellyfish" (one-jellyfish reels) / "which one are you today?" or "what colour is your brain today?"
instead of the send line (post.py; `ask` in posted.json; `count` in queue.json, added from the Mac's bank.json files: new queue entries
need it too). comments.py answers with replies that fit the question. Compare comments and shares ~23/12.

## 18/12/2026: orbit reels (Tal: "orbit is default. make reels with it.")
orbit-NNN.mp4 (18 s) from the website's orbit camera, made in the jellyfish project (reels/make_orbit_reels.py, bank media/2026-12-18-orbit-reels).
Kind 'tank' (approved tank first lines); release.py burns them like the hook reels (approved opening line + send/save line at the end);
post.py logs the same line. Four queued 18/12, alternating with close-ups. Compare reach with insights/compare.py after a few days.
