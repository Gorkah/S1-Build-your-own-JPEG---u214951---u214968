# P2 · Frontend for the video API

## Task

> Create a web frontend for the FastAPI video API. The user must be able to upload a video, choose a codec or an encoding ladder, see progress, and inspect the final result with the selected parameters. Create all necessary files in `practice2/`.

## Implementation

- Frontend: React + Vite in `practice2/frontend/`.
- Single-codec mode calls `POST /video/convert` with `codec` and `bitrate`.
- Ladder mode calls `POST /video/ladder` with `codec`.
- `XMLHttpRequest.upload.onprogress` reports the real browser upload percentage.
- FFmpeg processing is represented as an indeterminate processing state because the current API returns only when the backend job completes and does not expose a job-progress endpoint.
- Successful video responses are previewed in a `<video>` element and can be downloaded. Ladder responses are downloadable ZIP files.
- `practice1/practice1.py` now allows the local Vite origins through CORS: `http://localhost:5173` and `http://127.0.0.1:5173`.

## Run

Terminal 1:

```powershell
cd practice1
docker compose up --build
```

Terminal 2:

```powershell
cd practice2/frontend
npm install
npm run dev
```

Open `http://localhost:5173`.

## Verification

- `npm install`: completed successfully; 20 packages installed and npm reported 0 vulnerabilities.
- `npm run build`: passed with Vite 8.4.5.
- `npm run preview -- --host 127.0.0.1`: served the built app with HTTP 200 on port 4173.
- `docker compose config`: passed.
- Python syntax compilation for the modified API and FFmpeg adapter: passed using a writable external pycache directory.
- Host-side Python API tests were not run because the host interpreter does not have FastAPI installed; the API image installs the pinned dependencies from `practice1/requirements.txt`.
