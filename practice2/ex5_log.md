# P2 · Exercise 5: Stream it

## Task

> /p2-endpoint Exercise 5 – Stream it. Create POST /video/hls that encodes the ladder of exercise 4 and packages it as HLS with a master playlist, reusing the ladder code. Serve the result from the API and add a web player page that plays it and shows which quality is playing, so we can record it switching. Add tests and save the log in practice2/ex5_log.md.

## What the agent did

- Adapter (`ffmpeg/server.py`): the per-rung encoding moved into `_encode_ladder()`, shared by `run_ladder` (ZIP output unchanged) and the new `run_hls`. `run_hls` is H.264 only: it re-packages each rung with stream copy into ~2 s `.ts` segments (`-f hls -hls_time 2 -hls_playlist_type vod`, one `{h}p.m3u8` per rung) and builds `master.m3u8` with the pure function `build_master_playlist()` (`BANDWIDTH` = peak segment bits/s, `AVERAGE-BANDWIDTH` = average, `RESOLUTION`, `CODECS` from the rung's profile/level). Returns everything as a ZIP. Route `/hls`.
- API (`practice1.py` + `api/`): `POST /video/hls` receives the video, calls the adapter, and extracts the ZIP into `streams/<uuid>/` — only flat `.m3u8`/`.ts` members are accepted (`api/streams.py`, path traversal or other extensions → 502), size-capped at 1 GB. It returns `master_url`, `player_url` and the variants. The directory is served at `/streams` via `StaticFiles`, and `GET /player` serves [`static/player.html`](../practice1/static/player.html).
- Player: plain page using `hls.js@1.5.20` (jsdelivr). It shows a big overlay with the rendition currently playing ("Playing: 720p · 2.6 Mbps"), a switch event log, per-quality buttons and a "Cap bandwidth" selector (`autoLevelCapping`) to demo switching without a slow network.
- `streams/` is a named Docker volume; `.m3u8` is served as `application/vnd.apple.mpegurl` and `.ts` as `video/mp2t` (registered explicitly, Windows' mimetypes lacks them).

## What had to be fixed

- The one-frame tail segment (0.033 s, keyframe forced at t=20 s) inflated `BANDWIDTH` up to 57.8 Mbps — hls.js would never auto-pick the top rungs. The peak is now computed only over segments of 1 s or more.
- Windows' mimetypes registry does not know `.m3u8`/`.ts`; the types are registered explicitly.
- Uncommitted work was lost with a `discard changes`; it was recovered from the Docker images built the day before and ported onto the refactored API.

## Results

- Tests: **93 passed, 98 % coverage** (local) · **88 passed, 4 skipped** (Docker).
- Real request with 20 s of BBB: `POST /video/hls` → **200 in 58 s**.
- `ffprobe http://localhost:8000/streams/<id>/master.m3u8` lists **4 programs**; segment playlists are VOD with 2 s `EXTINF`s; `BANDWIDTH` peaks are 1.3–1.4× the averages (6.2/3.7/1.8/1.1 Mbps); master copy in [`ex5/master.m3u8`](ex5/master.m3u8).
- Player for the real stream: `http://localhost:8000/player?src=/streams/0730669c12814ef6b42ecae54722e648/master.m3u8`

## How to record the GIF

1. Open the player URL above in a browser and press play.
2. Use the "Cap bandwidth" select (or the quality buttons) to force a lower level; the overlay shows the switch (e.g. "Playing: 1080p" → "Playing: 360p") and it is logged with a timestamp.
3. Record with ScreenToGif or Xbox Game Bar (Win+Alt+R) and save it as `practice2/ex5/quality_switch.gif`.

## Recording

![HLS player switching quality](ex5/quality_switch.gif)

[`ex5/quality_switch.gif`](ex5/quality_switch.gif): Player forced to 1080p → 360p → 720p → 480p → 1080p with the quality buttons. 
