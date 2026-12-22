# Practice 1 – JPEG as a Service

Gorka Hernández Villalón · Gerard Hernández Troya

Our S1 JPEG code (color conversion, chroma subsampling, mini-JPEG, JPEG vs JPEG2000 battle) exposed as a REST API with FastAPI, running in Docker together with a separate FFmpeg container.

## What it does

| Endpoint | Input | Output |
|---|---|---|
| `GET /health` | – | `{"status": "ok"}` |
| `POST /color/rgb-to-yuv` | JSON `{"rgb": [r, g, b]}` (0–255) | JSON `{"yuv": [y, u, v]}` |
| `POST /image/resize` | image + `factor` (>0, the image is divided by it) + `algorithm` (`bicubic` / `neighbor`) | resized PNG |
| `POST /image/chroma` | image + `subsampling` (`4:4:4` / `4:2:2` / `4:2:0`) | PNG after chroma subsampling |
| `POST /jpeg/encode` | image + `quality` (1–100) | JSON with `size`, `psnr`, `width`, `height` (our S1 mini-JPEG, grayscale) |
| `POST /battle` | image + `target_size` (bytes) | JSON with `size`, `psnr`, `ssim` and the parameter used for JPEG and JPEG2000 |
| `POST /video/convert` | video file (≤ 200 MB) + `codec` (`h264` / `vp8` / `vp9` / `h265` / `av1`) + `bitrate` (100–20000 kbps, default 2000) | converted video (WebM for vp8/vp9, MP4 for h264/h265/av1) |
| `POST /video/ladder` | video file (≤ 200 MB) + `codec` (same list, default `h264`) | ZIP with a 1080p/720p/480p/360p encoding ladder + `ladder.json` manifest |
| `POST /video/hls` | video file (≤ 200 MB) | JSON with `master_url`/`player_url`; the HLS ladder (VOD, 2 s segments) is served under `/streams/<id>/` |
| `GET /player` | `?src=/streams/<id>/master.m3u8` | HTML player (hls.js) that shows the rendition playing |

The API also contains the S2 `/video/*` endpoints. They need `S2/bbb_sunflower_1080p_30fps_normal.mp4`, which is not in the repo (too big) and is not copied into the Docker image, so they return 503 when the file is missing.

## Architecture

```mermaid
flowchart LR
    client["Client<br/>curl · browser · /docs"]

    subgraph compose["docker-compose (default network)"]
        subgraph api["api container · python:3.11-slim · port 8000"]
            fastapi["FastAPI app<br/>practice1.py"]
            s1["S1/services<br/>JPEGImageCodec"]
            fastapi -->|"/jpeg/encode"| s1
        end
        subgraph ff["ffmpeg container · python:3.11-slim + ffmpeg · port 8081 (internal)"]
            server["HTTP adapter<br/>ffmpeg/server.py"]
            bin["ffmpeg / ffprobe<br/>(subprocess)"]
            server --> bin
        end
    end

    client -->|"HTTP :8000"| fastapi
    fastapi -->|"HTTP POST with the image bytes<br/>/resize · /chroma · /battle · video"| server
    server -->|"PNG / JSON"| fastapi
```

- `/health`, `/color/rgb-to-yuv` and `/jpeg/encode` run inside the API container.
- `/image/resize`, `/image/chroma` and `/battle` send the uploaded image to the FFmpeg container over HTTP (`FFMPEG_SERVICE_URL=http://ffmpeg:8081`). There is no shared volume: the image goes in the request body and the result comes back in the response.
- The API container only starts once the FFmpeg container passes its `/health` healthcheck. Both containers have a healthcheck, run as a non-root user, and the FFmpeg container is limited to 2 CPUs and 2 GB of RAM.

## Project structure

```
practice1/
├── practice1.py        # FastAPI app (all endpoints)
├── Dockerfile          # API image (build context = repo root, non-root user)
├── requirements.txt    # pinned dependencies
├── docker-compose.yml  # api + ffmpeg
├── pytest.ini
├── tests/              # pytest + TestClient tests (FFmpeg mocked)
└── ffmpeg/
    ├── Dockerfile      # FFmpeg image
    └── server.py       # small HTTP server that runs ffmpeg
S1/services/            # S1 classes reused by the API
```

## How to run it

Requirements: Docker Desktop (with `docker compose`). For the local run without Docker you also need Python 3.11+.

```bash
git clone https://github.com/Gorkah/S1-Build-your-own-JPEG---u214951---u214968.git
cd S1-Build-your-own-JPEG---u214951---u214968/practice1
docker compose up --build
```

Then open http://localhost:8000/docs.

### Run the tests

```bash
# inside Docker
docker compose run --rm api pytest --cov=practice1 --cov-report=term-missing

# or locally (from practice1/)
pip install -r requirements.txt
python -m pytest --cov=practice1 --cov-report=term-missing
```

## curl examples

Run them from the repo root with the containers up. `S1/ex4/mamut.png` is an image that is already in the repo.

```bash
# Health
curl http://localhost:8000/health

# RGB -> YUV
curl -X POST http://localhost:8000/color/rgb-to-yuv \
  -H "Content-Type: application/json" \
  -d '{"rgb": [255, 0, 0]}'

# Resize (image 4 times smaller, nearest neighbor)
curl -X POST http://localhost:8000/image/resize \
  -F "file=@S1/ex4/mamut.png" -F "factor=4" -F "algorithm=neighbor" \
  -o resized.png

# Chroma subsampling 4:2:0
curl -X POST http://localhost:8000/image/chroma \
  -F "file=@S1/ex4/mamut.png" -F "subsampling=4:2:0" \
  -o chroma_420.png

# Mini-JPEG
curl -X POST http://localhost:8000/jpeg/encode \
  -F "file=@S1/ex4/mamut.png" -F "quality=50"

# JPEG vs JPEG2000 battle (target 20 KB)
curl -X POST http://localhost:8000/battle \
  -F "file=@S1/ex4/mamut.png" -F "target_size=20000"
```

On Windows PowerShell use `curl.exe` instead of `curl`, and put each command on one line (or replace `\` with a backtick).
