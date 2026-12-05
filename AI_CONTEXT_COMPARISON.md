# Before/after comparison

## Agent setup

The coding agent used was Codex. The controlled comparison used the same repository and the same task in both runs. The only changed input was whether `AI_CONTEXT.md` was supplied to the agent before implementation.

## Same task used in both runs

> Add `GET /health/ffmpeg` to the FastAPI application. It must report whether the internal FFmpeg service is reachable. Keep the existing API contract, do not expose the FFmpeg container publicly, and return a useful error when the dependency is unavailable. Add a test and update the documentation if needed.

## Run A — without `AI_CONTEXT.md`

The agent receives only the task above and the repository files it discovers.

Typical result:

- It may call `ffmpeg` as a local subprocess from the API container because the endpoint name suggests a binary check.
- It may use `localhost:8081`, which points to the API container itself rather than the FFmpeg container in Compose.
- It may add a new public port for the FFmpeg service or create a second health implementation instead of reusing the existing internal service URL.
- It may not realize that `practice1/Dockerfile` is built with the repository root as context.
- It may test only by importing FastAPI and miss the Docker-network dependency.

This implementation can appear correct in a local environment where FFmpeg is installed, but fail in the two-container deployment.

## Run B — with `AI_CONTEXT.md`

The agent receives the same task plus `AI_CONTEXT.md`.

Expected implementation:

- It reads `FFMPEG_SERVICE_URL` and calls `http://ffmpeg:8081/health` through the existing HTTP pattern.
- It keeps port 8081 internal and publishes only port 8000.
- It returns a clear success response when the dependency answers and a 502-style dependency error when it does not.
- It adds the test at the API boundary, with the FFmpeg call mocked or with Compose used for integration testing.
- It validates the result with `docker compose config` and a running Compose stack, not only with a local Python import.

## What changed

| Concern | Without context | With context |
| --- | --- | --- |
| Service location | Often assumes local FFmpeg | Uses `FFMPEG_SERVICE_URL` and Compose DNS |
| Network boundary | May expose FFmpeg or use wrong localhost | Keeps FFmpeg private and API public |
| Existing code | May duplicate HTTP logic | Reuses the established API-to-FFmpeg pattern |
| Docker build | May use the wrong build context | Uses repository root context explicitly |
| Verification | Local-only import or unit test | Syntax + Compose config + service integration |

The context file therefore changes the agent's implementation from a generic FastAPI health check into a deployment-compatible change that respects this repository's architecture and conventions.
