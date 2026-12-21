# P2 · Exercise 3: Codec Wars

## Task

> /p2-endpoint Exercise 3 – Codec Wars. Encode the first 20 s of BBB with VP8, VP9, H.265 and AV1 at the same bitrate (500, 1000 and 2000 kbps), reusing the encoder settings of /video/convert. Measure encoding time, file size and VMAF with FFmpeg libvmaf, and produce a table and a chart. Do not write the analysis.

## Setup

- Script: [`ex3/codec_wars.py`](ex3/codec_wars.py) (host Python, matplotlib chart).
- The API's FFmpeg 7.1 image has no `libvmaf`, so everything ran in `linuxserver/ffmpeg@sha256:5184b5d62c856b42d358e15758a1e89d020237bfde1e870b19b0afe4b2ad6832` (FFmpeg 9.0.2; has libvmaf, libvpx, libvpx-vp9, libx265, libsvtav1), for both encoding and VMAF.
- Reference: [`ex3/ref_20s.mp4`](ex3/) = first 20 s of `S2/bbb_sunflower_1080p_30fps_normal.mp4`, video-only stream copy. ffprobe: 600 frames, 1920×1080, 30 fps.
- Encoder settings: `CONVERT_CODECS` imported from [`practice1/ffmpeg/server.py`](../practice1/ffmpeg/server.py) via importlib — same presets as `/video/convert` (libvpx `deadline good cpu-used 4`, libvpx-vp9 `+row-mt 1`, libx265 `preset fast`, libsvtav1 `preset 8`), audio dropped.
- Rate control: two passes for all four codecs (stats files verified per run): `-pass 1/2 -passlogfile` for VP8, VP9 and AV1; `-pass 1/2 -x265-stats` for H.265.
- Timing: ffmpeg `-benchmark` rtime summed over both passes, encodes run strictly sequentially, API stack idle. Machine: 12 logical CPUs; `libvmaf n_threads=12`.
- VMAF: default model vs the reference, JSON log; distorted frame count checked against the reference (600/600 everywhere). Frames are paired by index (`settb=1/30,setpts=N` on both inputs), not by timestamp — see "What had to be fixed".

## Results

| Codec | Target kbps | Actual kbps | Size (MB) | Encode rtime (s) | Encode wall (s) | VMAF mean | VMAF min |
|---|---|---|---|---|---|---|---|
| vp8 | 500 | 908.3 | 2.169 | 25.83 | 27.00 | 58.886 | 30.854 |
| vp8 | 1000 | 1114.4 | 2.661 | 25.10 | 26.22 | 70.851 | 31.032 |
| vp8 | 2000 | 2000.5 | 4.777 | 25.91 | 27.05 | 85.645 | 64.09 |
| vp9 | 500 | 488.9 | 1.168 | 35.08 | 36.30 | 82.336 | 66.568 |
| vp9 | 1000 | 924.7 | 2.208 | 35.97 | 37.16 | 89.542 | 77.528 |
| vp9 | 2000 | 1861.7 | 4.446 | 42.04 | 43.25 | 93.769 | 83.134 |
| h265 | 500 | 512.7 | 1.222 | 15.52 | 16.81 | 81.472 | 69.6 |
| h265 | 1000 | 1020.5 | 2.433 | 17.02 | 18.44 | 89.842 | 80.857 |
| h265 | 2000 | 2034.0 | 4.850 | 17.77 | 18.98 | 94.554 | 88.241 |
| av1 | 500 | 498.2 | 1.190 | 8.03 | 9.44 | 85.775 | 42.218 |
| av1 | 1000 | 1001.3 | 2.391 | 9.28 | 10.66 | 92.252 | 82.022 |
| av1 | 2000 | 1997.6 | 4.771 | 9.74 | 11.28 | 95.519 | 87.443 |

![Codec Wars chart](ex3/codec_wars.png)

Files: [`results.md`](ex3/results.md) · [`results.csv`](ex3/results.csv) · [`results.json`](ex3/results.json) · [`codec_wars.png`](ex3/codec_wars.png). Encoded videos (`bbb_{codec}_{rate}k.{webm,mp4}`), pass stats and per-run VMAF JSONs are kept under `ex3/` and `ex3/logs/` (gitignored).

## What had to be fixed

- `docker` is not on the host PATH: the script falls back to the Docker Desktop binary (`C:\Program Files\Docker\Docker\resources\bin\docker.exe`).
- `-benchmark`'s rtime line is logged at info level, so the first run with `-loglevel error` recorded `rtime 0.0`; encode passes now run at `-loglevel info`.
- VP8 could not reach the 500 kbps target (actual 908 kbps) and slightly overshot at 1000 kbps (1114 kbps); the numbers above are the achieved bitrates, and the chart plots actual kbps.
- VMAF first compared frames by timestamp; WebM rounds timestamps to ms, so VP8/VP9 frames were mispaired and scored 0. Fixed by comparing frame by frame.

## Analysis (written by us, without AI)

We can see in the charts that AV1 obtains the best VMAF for the three bitrates targeted but the vantatge decreases as the bitrate increases. AV1 is very interesting if we have low bandwidth connections. AV1 needs aprox 35% less bitrate to obtain the same quality that h265 on that point. Interpolation measure not exact.

But in this experiment we have several limitations like vp8 is the oldest codec and presents the worst efficiency in compression and pass the 500kbps bitrate solicitated in a 81,66%
We didnt have present the decoding.
Hardware compability of AV1 due to hardware.
AV1, VP8, VP9 loyalty free but h265 not.
Dataset only 20 seconds of video.
For example if we have some real world applications i will chose:
- AV1 for platforms like netflix, youtube. Also for slow conections, and to save long videos.
- H264 or VP8 not on the experiment but i will chose for compatibility and old hardware