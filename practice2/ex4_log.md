# P2 · Exercise 4: Encoding ladder

## Task

> /p2-endpoint Exercise 4 – Encoding ladder. Create POST /video/ladder in practice1/practice1.py that receives a video and a codec and returns an encoding ladder (1080p, 720p, 480p, 360p), reusing the /video/convert code instead of repeating it. Keyframes every 2 s so ex5 can package it as HLS. Add tests and save the log in practice2/ex4_log.md.

## What the agent did

Added `POST /video/ladder` in [`practice1.py`](../practice1/practice1.py). It receives a video and a `codec` (default `h264`) and returns a ZIP with `1080p.mp4` … `360p.mp4` and a `ladder.json` with the data of each rung.

Code reuse:

- `build_encode_args()` in [`ffmpeg/server.py`](../practice1/ffmpeg/server.py) builds the FFmpeg arguments from the `/video/convert` codec table. Both the converter and the ladder use it; the ladder only adds scaling and keyframes every 2 s.
- The API shares `_read_video_upload()` and `_safe_stem()` between both endpoints.
- `h264` was added to the codec table, so `/video/convert` supports it too.

## What had to be fixed

- The first real call returned 400: the function that reads the video height filtered by a field it did not ask ffprobe for. Fixed by adding that field.
- The rungs overshot the target bitrate by 15–29 %; we lowered the cap to 1.1x the target (`-maxrate`/`-bufsize`).

## Results

- Tests: **85 passed, 94 % coverage** (local) · **82 passed, 3 skipped** (Docker).
- Real request with 20 s of BBB: **200 in 58 s**, 22 MB ZIP.
- Keyframes at 0, 2, 4 … 18 s in all four rungs (checked with ffprobe).

| Rung | Resolution | Target kbps | Real kbps (video + audio) | VMAF |
|---|---|---|---|---|
| 1080p | 1920×1080 | 4500 | 4270 | 95.2 |
| 720p | 1280×720 | 2500 | 2498 | 87.0 |
| 480p | 854×480 | 1200 | 1302 | 73.1 |
| 360p | 640×360 | 700 | 828 | 59.4 |

VMAF is measured by upscaling each rung to 1080p and comparing it with the original ([`ladder_vmaf.py`](ex4/ladder_vmaf.py)). The real bitrate is 0–8 % below the target (video only).

## Ladder justification

- **Resolutions**: the usual 16:9 streaming steps. Each one has about half the pixels of the previous one, so the player always has a close step down.
- **Bitrates**: lower resolutions get more bits per pixel, because small frames are harder to compress.
- **1080p at 4500 kbps**: high quality (VMAF 95).
- **360p at 700 kbps**: low quality (VMAF 59), but the video keeps playing on slow mobile connections.
- **Keyframes every 2 s**: all rungs can be cut at the same points, so HLS can switch quality cleanly.
