# P2 · Exercise 1: Improve the agent

## Setup

I built on the [S2 prompts](../S2/PROMPTS.md) and kept using the existing API.

- [`AI_CONTEXT.md`](../AI_CONTEXT.md): project layout and how to run the API.
- [`.devin/global_rules.md`](../.devin/global_rules.md): rules for changing and testing the API.
- [`/p2-endpoint`](../.devin/skills/p2-endpoint/SKILL.md): reusable steps for adding and testing endpoints.

## First task

> Add `GET /health/ffmpeg` to check the private FFmpeg service and list its available codecs.

Devin used `/p2-endpoint` to add the route in [`practice1.py`](../practice1/practice1.py). The API asks the [private adapter](../practice1/ffmpeg/server.py) to run `ffmpeg -hide_banner -codecs`. The new endpoint returns `200` with `status` and `codecs`, or `502` if the check fails. The original `/health` is unchanged.

## Results

- `python -m pytest -q tests/test_health.py`: **6 passed**.
- Compose config was valid. Docker was not running, so Devin tested with local Uvicorn and FFmpeg instead.
- The local request found **502 codecs**, including `aac` and `h264`. With the adapter stopped, `/health/ffmpeg` returned **HTTP 502** and `/health` still returned **HTTP 200**.
