# Exercise 10 – Prompt battle

## Setup

- **Endpoint:** `POST /video/thumbnail` (new endpoint, so neither AI could copy existing code).
- **AIs:** Claude Opus and SWE-2, both used from Devin. Each one worked in its own git worktree (`battle-opus`, `battle-swe2`) created from the same commit (`cd59b65`), without seeing the other one's code.
- **Same prompt for both:**

> Create a new endpoint POST /video/thumbnail in practice1/practice1.py, using the FFmpeg container like the other video endpoints. It receives a `second` form field (0–600) and returns a PNG image of the Big Buck Bunny frame (S2/) at that second. Return 422 for invalid values and 503 if the video is missing. Add tests in practice1/tests/test_video.py.

- **How we evaluated:** we wrote 5 acceptance tests *before* the battle (same file for both, not shown to the AIs), ran each AI's own tests, and then tested each version for real with `docker compose up` and `curl`.
- The generated code of each AI is in `claude_opus.patch` and `swe2.patch`.

## Comparison

| | Claude Opus | SWE-2 |
|---|---|---|
| Does it work? (real Docker test) | ✅ Yes | ✅ Yes |
| Lines of code added | 54 | 60 |
| Own tests added | 6 | 5 |
| Tests passing (whole suite, local + Docker) | 64 / 64 | 63 / 63 |
| Our acceptance tests | 5 / 5 | 5 / 5 |
| Time to generate | ~22 s | ~38 s |
| Time spent fixing it | 0 (worked first time) | 0 (worked first time) |
| PNG output (s = 0, 30, 60, 599.5, 600) | Valid 1920×1080, ~3–4 s per request | Identical bytes, ~3–4 s per request |
| `second` = -1, 601, abc, nan, inf | 422 | 422 |
| No `second` field | 422 (field required) | 200 (uses 0 by default) |
| FFmpeg timeout | 120 s | 30 s (default) |
| Extra | — | `Content-Disposition` with file name |

Both generated almost the same FFmpeg command (`-ss <second> -i video -frames:v 1 -f image2pipe -vcodec png`), so the images are byte-identical.

## Verdict

It is practically a tie: both versions work at the first attempt, pass all the tests and return exactly the same images. We choose **Claude Opus** for small details: it is a bit shorter, it treats `second` as required (the prompt says the endpoint "receives" it, so a request without it should be an error, not a silent frame 0), it rejects `nan` explicitly with `allow_inf_nan=False`, and it uses a longer timeout, which is safer because the API sends the whole 276 MB video to the FFmpeg container. SWE-2 adds a nice file name in `Content-Disposition`. Note that both AIs had the context of our repository (same patterns as the previous video endpoints), which explains why neither needed fixes; with a less clear codebase the difference would probably be bigger.
