# AI context for S1

## Project purpose

This repository is a university image-compression project. The code is intentionally educational: readable algorithms and reproducible experiments are more important than production-level optimization.

## Repository layout

```text
S1/
  services/                 Reusable S1 classes
  app/main.py               Original seminar demonstration
  tests/                    Pytest tests for the S1 classes and FFmpeg integration
practice1/
  practice1.py              FastAPI application
  Dockerfile                API image
  docker-compose.yml        API + FFmpeg services
  ffmpeg/
    server.py               Small HTTP adapter around the ffmpeg binary
    Dockerfile               FFmpeg service image
PROMPTS.md                  Prompts and manual fixes from previous tasks
```

## FastAPI conventions

- The public API is `practice1/practice1.py` and the FastAPI object is named `app`.
- Run the API with Uvicorn; Swagger is available at `/docs`.
- Upload endpoints use multipart form fields. Image responses are returned as PNG bytes with `Content-Type: image/png`.
- JSON endpoints use Pydantic request/response models where a stable schema is useful.
- Invalid images should return HTTP 400; invalid user parameters should be rejected by FastAPI validation with HTTP 422.
- Preserve the existing `/health` endpoint and the existing endpoint paths unless the task explicitly asks for a breaking change.

## Existing API

| Endpoint | Input | Output | Processing owner |
| --- | --- | --- | --- |
| `GET /health` | none | JSON status | API |
| `POST /color/rgb-to-yuv` | JSON `{ "rgb": [r, g, b] }` | JSON Y/Cb/Cr values | API |
| `POST /image/resize` | image, `factor`, `algorithm` | PNG | FFmpeg service |
| `POST /image/chroma` | image, `subsampling` | PNG | FFmpeg service |
| `POST /jpeg/encode` | image, `quality` | JSON size/PSNR | API + S1 mini-JPEG |
| `POST /battle` | image, `target_size` | JSON JPEG/JPEG2000 metrics | FFmpeg service |

## Calling FFmpeg

The API container does not invoke a local FFmpeg binary for image operations. It calls the internal URL in `FFMPEG_SERVICE_URL`, which defaults to `http://ffmpeg:8081` in Compose. The API sends the uploaded image as the raw HTTP request body and sends operation parameters as query parameters.

The FFmpeg container runs `practice1/ffmpeg/server.py`, a small standard-library HTTP server. It exposes `/health`, `/resize`, `/chroma`, and `/battle` on port 8081. The FFmpeg service is internal-only; Compose publishes only API port 8000.

`/battle` searches FFmpeg JPEG quality values 2–31 and representative JPEG2000 `layer_rates`, selects the encoded file closest to the requested target size, then measures PSNR and SSIM against the uploaded reference in grayscale.

## Docker workflow

The Compose file is `practice1/docker-compose.yml` and uses the repository root as its build context because both `practice1/` and `S1/services/` are needed.

```powershell
cd practice1
docker compose up --build
```

Use `docker compose down` to stop the stack. Do not add a second standalone API container on port 8000 when testing Compose.

## S1 services and tests

- `S1/services/` contains `ColorTranslation`, `JPEGBlockCodec`, `JPEGImageCodec`, `RunLengthEncoding`, and `DWTCodec`.
- The S1 tests live in `S1/tests/` and are configured by `S1/pytest.ini`.
- Run them from `S1/` with `python -m pytest -q`.
- Tests may require local FFmpeg, NumPy, SciPy, Pillow, and Matplotlib.
- Preserve the educational implementation; do not replace it with an external JPEG library without an explicit request.

## Agent instructions

Use Codex as the coding agent for this repository. Before changing code, read this file and inspect the relevant existing endpoint, service, Dockerfile, Compose file, and tests. Prefer small patches. After changes, run syntax checks, `docker compose config`, relevant service tests, and the full Compose stack when Docker is available. Record prompts and material manual corrections in `PROMPTS.md` when the exercise asks for them.
