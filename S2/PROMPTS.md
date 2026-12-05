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
