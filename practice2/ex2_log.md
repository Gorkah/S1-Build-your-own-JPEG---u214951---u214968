# P2 · Exercise 2: Codec converter

## Task

> /p2-endpoint Exercise 2 – Codec converter. Create POST /video/convert in practice1/practice1.py. It receives any video file and a `codec` parameter (vp8, vp9, h265 or av1) and returns the converted video, using the FFmpeg container like the other video endpoints. Add tests and save the log in practice2/ex2_log.md.

## What the agent did

Devin thr agent used `/p2-endpoint` and added `POST /video/convert` in [`practice1.py`](../practice1/practice1.py). It accepts a multipart `file` (max 200 MB), a `codec` form field (`vp8`, `vp9`, `h265`, `av1`) and a `bitrate` form field (100–20000 kbps, default 2000). The API forwards the raw bytes to the new [`/convert`](../practice1/ffmpeg/server.py) route in the FFmpeg adapter, which transcodes with a per-codec argument table (`libvpx` / `libvpx-vp9` + `libopus` → WebM, `libx265` / `libsvtav1` + `aac` → MP4 with `+faststart`) and returns the converted file as an attachment.

## What had to be fixed by hand

- The first real conversion failed for `h265` and `av1` with HTTP 400: the native `aac` encoder rejects audio with a non-standard channel layout (`Unsupported channel layout "6 channels"`). The fix was adding `-ac 2` (stereo downmix) to the audio arguments of all four codecs.
- The `run_convert` unit test tried to load `ffmpeg/server.py` from inside the API image, where that file does not exist; it now skips in that environment instead of failing.

## Results

- `python -m pytest -q --cov=practice1` (local): **76 passed, 94 % coverage**.
- `docker compose run --rm api pytest -q` (real Docker): **75 passed, 1 skipped** (the `run_convert` validation test, skipped inside the API image).
- Real request against `http://localhost:8000/video/convert` with [`ex2/sample_10s.mp4`](ex2/) (10 s, 1280×720 H.264 + AAC, 951 KB) at bitrate 2000:

| Codec | Status | Time | Output size | Container | Video | Audio |
|---|---|---|---|---|---|---|
| vp8 | 200 | 19.6 s | 2,945,640 B | WebM | vp8 1280×720 | opus 2ch |
| vp9 | 200 | 11.6 s | 2,259,972 B | WebM | vp9 1280×720 | opus 2ch |
| h265 | 200 | 11.6 s | 3,696,994 B | MP4 | hevc 1280×720 | aac 2ch |
| av1 | 200 | 14.3 s | 2,202,687 B | MP4 | av1 1280×720 | aac 2ch |

Edge cases against the real API: `codec=x264` → **422**, a non-video file → **400**.

Outputs saved in [`ex2/`](ex2/) as `sample_10s_{vp8,vp9,h265,av1}.{webm,mp4}` (ignored by Git).

## What we have to fix

- The audio broke H.265 and AV1. The fist real test with BBB return 400 in those codecs. FFMPEG return unsupported layout '6 channels' because the BBB audio has 6 channels without a standard distribution and the AAC codec cannot handle it. We fix it adding -ac 2 downgrade to stereo on the 4 codecs.
- A test failed inside Docker because run_convert load ffmpeg/server.py and that file wasn't on the image of the API, and throws filenotfounderror with the docker command