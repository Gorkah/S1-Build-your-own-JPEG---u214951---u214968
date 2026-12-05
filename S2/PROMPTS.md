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
