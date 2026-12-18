# Prompts — S2

## Prompt 1 — Resolution

> **Resolution**
>
> - Create an endpoint to change the resolution of Big Buck Bunny (FFmpeg in the backend)
> - Free interpretation: output as you want
>
> 
>
> The video is located in `S2` at the project root, and this `PROMPTS.md` must be created inside `S2` for the exercises in this block. Do not use the root `PROMPTS.md`.

## Manual decisions and fixes

- Interpreted the endpoint as `POST /video/resolution` with `width` and `height` form fields.
- The API reads the bundled Big Buck Bunny file from `S2` and sends its bytes to the internal FFmpeg service.
- The FFmpeg service scales with the `lanczos` filter, encodes H.264/AAC, and returns a fragmented MP4 suitable for an HTTP response.
- Copied the video into the API image so the endpoint works from Docker Compose without depending on a host path or a shared volume.
- Added validation for positive resolutions, with maximum values of 3840×2160 to prevent accidental oversized jobs.

## Prompt 2 — Chroma subsampling

> **3) Chroma subsampling**
>
> - Create an endpoint to change the chroma subsampling of a video
> - Compare file sizes: 4:4:4 vs 4:2:2 vs 4:2:0
>
> **Deliver: endpoint + prompt + size comparison**

## Size comparison

The three encodings use the same five-second segment of Big Buck Bunny, H.264 codec, `fast` preset, CRF 23, audio codec, and MP4 output settings. Only the pixel format changes. The five-second segment keeps the comparison practical while remaining identical for all three encodings; the endpoint itself processes the complete video.

| Chroma format | FFmpeg pixel format | File size (bytes) |
| --- | --- | ---: |
| 4:4:4 | `yuv444p` | 705,417 |
| 4:2:2 | `yuv422p` | 696,819 |
| 4:2:0 | `yuv420p` | 620,634 |

The expected trend is visible: 4:2:0 is the smallest because it stores the least chroma information, while 4:4:4 retains full chroma resolution and is the largest.

## Prompt 3 — Video info

> **4) Video info**
>
> - Create an endpoint that reads a video and returns at least 5 relevant data
> - Use `ffprobe` with JSON output: codec, profile/level, bitrate, fps, pix_fmt, duration…
>
> **Deliver: endpoint + an example JSON response**

## Example response

`POST /video/info` accepts a video upload and returns normalized data extracted by `ffprobe`:

```json
{
  "codec": "h264",
  "profile": "High",
  "level": 41,
  "bitrate": 2998715,
  "fps": "30/1",
  "pix_fmt": "yuv420p",
  "duration": 634.533333,
  "width": 1920,
  "height": 1080,
  "format": "mov,mp4,m4a,3gp,3g2,mj2",
  "file_size": 276134947
}
```

This example was obtained by uploading `bbb_sunflower_1080p_30fps_normal.mp4`; the endpoint returns the corresponding values reported for each uploaded video.

## Prompt 4 — The BBB container

> **5) The BBB container**
>
> - Cut BBB into a 20 seconds video
> - Export its audio as AAC mono, as MP3 stereo with a lower bitrate, and as AC3
> - Package the video + the 3 audio tracks in a single .mp4 with FFmpeg
>
> **Deliver: endpoint + ffprobe output of the final MP4 showing 4 tracks**
>
> The BBB video is inside `S2`. Create the output folder `S2/BBB_Ejercicio_5`.

## Exercise 5 output

The endpoint is `POST /video/bbb-container`. It uses the bundled BBB, cuts 20 seconds, creates the three requested audio encodings, and returns the final MP4 with all four streams. The generated local artifacts are in `S2/BBB_Ejercicio_5`:

- `bbb_20s_video.mp4`
- `bbb_audio_aac_mono.m4a`
- `bbb_audio_mp3_stereo.mp3`
- `bbb_audio_ac3.ac3`
- `bbb_20s_4tracks.mp4`
- `ffprobe_output.json`

The final `ffprobe` output reports `nb_streams: 4`, with one H.264 video stream and three audio streams: AAC mono, MP3 stereo at 64 kb/s, and AC3 stereo at 192 kb/s.

## Prompt 5 — Track counter

> **6) Track counter**
>
> - Create an endpoint that reads an MP4 and says how many tracks it contains
> - And the type and codec of each track
>
> **Deliver: endpoint tested with your MP4 from exercise 5**

## Exercise 6 test response

The endpoint is `POST /video/tracks`. Tested with `BBB_Ejercicio_5/bbb_20s_4tracks.mp4`, it returns:

```json
{
  "track_count": 4,
  "tracks": [
    {"index": 0, "type": "video", "codec": "h264"},
    {"index": 1, "type": "audio", "codec": "aac"},
    {"index": 2, "type": "audio", "codec": "mp3"},
    {"index": 3, "type": "audio", "codec": "ac3"}
  ]
}
```

## Prompt 6 — Macroblocks & motion vectors (exercise 7)

> Create a new endpoint POST /video/motion-vectors that takes the first 10 seconds of Big Buck Bunny (S2/) and returns an MP4 showing the macroblocks and the motion vectors. First tell me the FFmpeg command you will use, then implement it and add a test.

### First command given by the AI

```
ffmpeg -flags2 +export_mvs -export_side_data venc_params -t 10 -i bbb.mp4   -vf "codecview=mv=pf+bf+bb:block=1" -an -c:v libx264 -preset veryfast -crf 23 out.mp4
```

- `-flags2 +export_mvs`: the H.264 decoder exports the motion vectors.
- `-export_side_data venc_params`: exports the block info used by `block=1` to draw the macroblocks.
- `codecview=mv=pf+bf+bb`: draws the arrows of P-frames and B-frames.

### How we verified it

- We ran the command inside the FFmpeg container (FFmpeg 7.1): no errors.
- We extracted frames at 2 s and 6 s and compared them with the original video: the grid and the arrows only appear in the processed video (`S2/Ejercicio_7/frame_2s.png`, `frame_6s.png`).
- Common mistakes we checked: without `-flags2 +export_mvs` the video has no arrows and FFmpeg shows no error, and old options like `-debug vis_mb_type` no longer exist in FFmpeg 4.4+.

### Manual fixes

- The video endpoints returned 503 because the video was removed from the Docker image in P1. We mounted `S2/` as a read-only volume in docker-compose.
- The API waited only 30 s for FFmpeg; this endpoint now uses a 300 s timeout (it takes ~11 s).

### Result

`POST /video/motion-vectors` → 200, a 10 s MP4 (`S2/Ejercicio_7/bbb_motion_vectors.mp4`, not uploaded to GitHub).

## Prompt 7 — YUV histogram (exercise 8)

> Create a new endpoint POST /video/yuv-histogram in practice1/practice1.py, using the FFmpeg container like the other video endpoints. It must take the first 10 seconds of Big Buck Bunny (S2/) and return an MP4 showing the YUV histogram (use the FFmpeg histogram filter). First tell me the FFmpeg command you will use, then implement it and add a test.

### FFmpeg command

```
ffmpeg -t 10 -i bbb.mp4 -filter_complex \
  "[0:v]scale=-2:720,split[v][h]; \
   [h]histogram=display_mode=stack:level_height=200,scale=-2:720[hist]; \
   [v][hist]hstack,format=yuv420p" \
  -an -c:v libx264 -preset veryfast -crf 23 out.mp4
```

- `split`: one copy of the video is shown, the other goes to the `histogram` filter.
- `histogram=display_mode=stack`: Y, U and V histograms stacked vertically.
- `hstack`: video on the left, histograms on the right, both 720 px high.

### How we verified it

- The command runs without errors inside the FFmpeg container.
- We extracted a frame at 5 s (`S2/Ejercicio_8/frame_5s.png`): the video is on the left and the three histograms on the right. The histogram is computed directly on the YUV input (no RGB conversion before the filter).
- The result makes sense: in the bright sky scene Y is concentrated on high values, and U and V are narrow peaks around the middle (low saturation colors).

### Result

`POST /video/yuv-histogram` → 200, a 10 s MP4 (`S2/Ejercicio_8/bbb_yuv_histogram.mp4`, not uploaded to GitHub). Tests: 55 passing locally and in Docker.

## Prompt 8 — GOP explorer (exercise 9)

> Create a new endpoint POST /video/gop in practice1/practice1.py, using the FFmpeg container like the other video endpoints. It must:
> 1. Take the first 10 seconds of Big Buck Bunny (S2/) and encode it with H.264 using the -g (GOP size) and -bf (number of B-frames) values given as parameters.
> 2. Return a JSON with the frame type sequence (I / P / B) and the size of each frame (use ffprobe).
>
> Then run it with these combinations and save the results in a table: -g 250 -bf 0, -g 250 -bf 2, -g 30 -bf 2, -g 12 -bf 3. Add a test. Do not write the explanation paragraph, we will write it ourselves.

### FFmpeg commands

```
ffmpeg -t 10 -i bbb.mp4 -an -c:v libx264 -preset veryfast -crf 23 \
  -g G -keyint_min G -sc_threshold 0 -bf B -b_strategy 0 out.mp4
ffprobe -v error -select_streams v:0 -show_entries frame=pict_type,pkt_size -of json out.mp4
```

- `-sc_threshold 0`: x264 does not add extra I-frames at scene cuts, so the GOP size is exactly `-g`.
- `-b_strategy 0`: x264 always uses the requested number of B-frames.

### How we verified it

- We checked every sequence: with `-g 250` there is only an I-frame at frames 0 and 250, with `-g 30` every 30 frames, with `-g 12` every 12 frames, and the maximum number of consecutive B-frames is always the `-bf` value.
- The sum of the frame sizes in the JSON matches `total_size`.

### Result

| -g | -bf | Frames | I | P | B | Avg I size (B) | Avg P size (B) | Avg B size (B) | Total size (KB) |
|---|---|---|---|---|---|---|---|---|---|
| 250 | 0 | 300 | 2 | 298 | 0 | 73787 | 8941 | 0 | 2746 |
| 250 | 2 | 300 | 2 | 100 | 198 | 77426 | 14457 | 2079 | 1965 |
| 30 | 2 | 300 | 10 | 100 | 190 | 64884 | 13372 | 2096 | 2328 |
| 12 | 3 | 300 | 25 | 75 | 200 | 72575 | 11254 | 2240 | 3034 |

Full JSONs and table in `S2/Ejercicio_9/`. The explanation paragraph is written by us in `S2/Ejercicio_9/gop_comparison.md`.

## Prompt 9 — Prompt battle (exercise 10)

> Create a new endpoint POST /video/thumbnail in practice1/practice1.py, using the FFmpeg container like the other video endpoints. It receives a `second` form field (0–600) and returns a PNG image of the Big Buck Bunny frame (S2/) at that second. Return 422 for invalid values and 503 if the video is missing. Add tests in practice1/tests/test_video.py.

The same prompt was given to two AIs from Devin (Claude Opus and SWE-2), each in its own git worktree.

### How we verified it

- 5 acceptance tests written by us before the battle, run on both versions.
- Each version tested for real with `docker compose up` and `curl` (seconds 0, 30, 60, 599.5, 600 and invalid values).

### Result

Both work at the first attempt and return identical images. Comparison table and verdict in `S2/Ejercicio_10/prompt_battle.md`; generated code in `claude_opus.patch` and `swe2.patch`.
