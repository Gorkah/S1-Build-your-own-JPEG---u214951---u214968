# AI context

University project on image compression and video transcoding.

## Where things live

- `S1/services/`: image and JPEG code reused by the API.
- `S2/PROMPTS.md`: prompts and decisions from the video exercises.
- `practice1/`: FastAPI app (`practice1.py`), FFmpeg adapter (`ffmpeg/server.py`), Compose config and tests.
- `practice2/`: P2 submissions and task logs. Add new endpoints to `practice1/`, not here.
- `.devin/`: project rules and the `/p2-endpoint` skill.

## How the API works

- The public API runs on port `8000`, with Swagger at `/docs`. It calls the private FFmpeg adapter over HTTP (`FFMPEG_SERVICE_URL`, default `http://ffmpeg:8081`). Only the adapter runs `ffmpeg` or `ffprobe`.
- `/health` checks the API itself. `/health/ffmpeg` checks the adapter and lists available codecs.
- Public uploads use multipart forms. The API sends raw media bytes and query parameters to the adapter. Keep existing response formats and status codes: `400` for invalid images, `422` for invalid parameters and `502` if FFmpeg is unavailable.
- Some S2 routes need `S2/bbb_sunflower_1080p_30fps_normal.mp4`, which is not tracked in Git. Use small files for tests.
- `/video/convert` accepts an uploaded video (max 200 MB) plus `codec` and `bitrate` form fields and returns the video transcoded by the adapter: vp8/vp9 → WebM (libvpx/libvpx-vp9 + opus), h264/h265/av1 → MP4 (libx264/libx265/libsvtav1 + aac).
- `/video/ladder` returns a ZIP with a 1080p/720p/480p/360p encoding ladder (per-rung bitrates in `LADDER` in `ffmpeg/server.py`), keyframes every 2 s so rungs can be packaged as HLS, plus a `ladder.json` manifest. Both endpoints share `build_encode_args` (adapter) and `_read_video_upload`/`_safe_stem` (API).
- `/video/hls` packages the H.264 ladder as VOD HLS (2 s `.ts` segments + `master.m3u8`), unzips it into `streams/<id>/` (safe flat-member extraction in `api/streams.py`) and serves it at `/streams/`; `GET /player` is an hls.js page that displays the active rendition.

## Run and test

From `practice1/`, start with `docker compose up --build` and stop with `docker compose down`. With the Python requirements installed, run the health tests with `python -m pytest -q tests/test_health.py`.
