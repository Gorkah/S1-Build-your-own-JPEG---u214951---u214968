# Prompts and manual fixes

This file records the user prompts that drove the implementation of Practice 1 and the manual corrections made during development.

## Prompt 1 — FastAPI endpoints

> Four endpoints
>
> - POST /color/rgb-to-yuv → JSON in, JSON out
> - POST /image/resize → upload an image, get the resized image back
> - POST /image/chroma → upload an image, choose 4:4:4 / 4:2:2 / 4:2:0, get it back
> - POST /jpeg/encode → your mini-JPEG: returns the size and the PSNR
>
> Deliver: screenshot of each endpoint working in /docs

## Prompt 2 — Docker Compose

> Use docker-compose to launch both containers and make them interact: the API calls the FFmpeg container. How they talk is your decision. Recommended: a shared volume. Also valid: a tiny HTTP server in the FFmpeg container, a queue… Justify your choice in one paragraph. Deliver: docker compose up working + the paragraph.

## Prompt 3 — JPEG/JPEG2000 battle

> POST /battle — Your JPEG vs JPEG2000 battle from S1 (exercise 9), now as a service. Input: an image + a target file size. Output: JSON with PSNR and SSIM of each codec. Save every prompt in PROMPTS.md, plus what you had to fix by hand. Deliver: endpoint working + PROMPTS.md.

# Prompt 7 - Tests

>  Tengo una API FastAPI en practice1/practice1.py (objeto \`app\`) con estos endpoints:
    GET /health, POST /color/rgb-to-yuv, POST /image/resize, POST /image/chroma,
    POST /jpeg/encode y POST /battle.
    Los endpoints /image/resize, /image/chroma y /battle llaman a otro contenedor de FFmpeg
    a través de las funciones \`\_ffmpeg_transform\` y \`\_ffmpeg_json\`.
    Quiero que:
    1. Generes tests con pytest y TestClient para cada endpoint, en la carpeta practice1/tests/.
    2. Crees las imágenes de prueba en memoria con Pillow (no quiero subir imágenes al repo).
    3. Simules el contenedor de FFmpeg con monkeypatch para que los tests funcionen sin él.
    4. Pruebes casos correctos y también errores (valores fuera de rango, archivo que no es imagen...).
    5. La cobertura sea de al menos el 70%.
 
Explícame brevemente qué comprueba cada test.
## Manual fixes and decisions

- Fixed Pillow's resize keyword from `resampling` to `resample` after the first `/image/resize` request returned HTTP 500.
- Changed the Docker build instructions to use the repository root as the build context so both `practice1/` and `S1/services/` are available.
- Added `python-multipart` for file/form uploads and `httpx` for API-to-FFmpeg HTTP calls.
- Added a small HTTP adapter in the FFmpeg container because the stock `ffmpeg -version` container did not expose an operation API.
- Implemented `/battle` as a parameter search: JPEG tries FFmpeg quality values 2–31, while JPEG2000 tries representative `layer_rates`; for each codec, the result closest to `target_size` is selected before calculating PSNR and SSIM against the uploaded reference.
- Corrected 4:2:0 chroma sizing to halve both chroma width and chroma height.
