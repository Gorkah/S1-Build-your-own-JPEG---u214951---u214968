# Practice 2 video frontend

Small React + Vite client for the FastAPI video API.

## Run

Start the API first from `practice1/`:

```powershell
docker compose up --build
```

Then, in a second terminal:

```powershell
cd practice2/frontend
npm install
npm run dev
```

Open <http://localhost:5173>. The API base defaults to `http://localhost:8000`; override it with:

```powershell
$env:VITE_API_BASE_URL = "http://localhost:8000"
npm run dev
```

The single-codec mode calls `POST /video/convert` with a codec and bitrate. Ladder mode calls `POST /video/ladder`. Upload progress is measured with `XMLHttpRequest`; FFmpeg processing is shown as an indeterminate state because the API returns the result only when the backend job completes.

## Build check

```powershell
npm run build
```
