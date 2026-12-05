# AI Review – Infraestructura (Ejercicio 9)

Hemos pasado a una IA nuestros dos Dockerfiles (`practice1/Dockerfile`, `practice1/ffmpeg/Dockerfile`) y `practice1/docker-compose.yml` y le hemos pedido una revisión sobre: tamaño de imagen, ejecución como root, caché de capas, secretos y otras malas prácticas. El prompt está en `PROMPTS.md`.

## Tamaño de las imágenes (`docker images`)

| Imagen | Antes | Después |
|---|---|---|
| `practice1-api` | _pendiente_ | _pendiente_ |
| `practice1-ffmpeg` | _pendiente_ | _pendiente_ |

Nota: el Dockerfile original hacía `COPY S2/bbb_sunflower_1080p_30fps_normal.mp4`, y ese vídeo no está en el repo (está en `.gitignore`), así que la imagen de la API no se podía construir en un clon limpio. Para medir el "antes" se construyó con el vídeo presente en `S2/`.

## Sugerencias

| # | Sugerencia de la IA | Decisión | Justificación |
|---|---|---|---|
| 1 | Quitar el vídeo del S2 (`COPY S2/...mp4`) de la imagen de la API |  Aceptada | Es el cambio que más reduce el tamaño. Además el vídeo no es de la P1 y, al estar en `.gitignore`, rompía el build para cualquiera que clonara el repo. Si hace falta, se puede montar con un volumen. Los endpoints `/video/*` devuelven 503 si no está. |
| 2 | Imagen de FFmpeg más ligera (binario estático o imagen ya hecha en multi-stage) en vez de `apt-get install ffmpeg` |  Rechazada (por ahora) | Reduciría el tamaño, pero nuestro contenedor necesita Python para el servidor HTTP (`server.py`) y ffmpeg con soporte de JPEG2000 y libx264. Hacer el multi-stage bien es más trabajo y riesgo que lo que ganamos; lo dejamos como posible mejora para el bonus de imagen pequeña. |
| 3 | Quitar `scipy` de las dependencias para reducir tamaño |  Rechazada | No es una dependencia sobrante: `S1/services/jpeg_block_codec.py` usa `scipy.fft.dct`/`idct` para la DCT del mini-JPEG. Sin scipy, `/jpeg/encode` falla. |
| 4 | Usar `python:3.11-alpine` como imagen base |  Rechazada | numpy, scipy y Pillow no tienen wheels precompilados para Alpine (musl), así que habría que compilarlos: el build es mucho más lento, hay que instalar compiladores y la imagen final no sale necesariamente más pequeña que `slim`. |
| 5 | No ejecutar los contenedores como root (`useradd` + `USER appuser`) | Aceptada | Si alguien consigue ejecutar código a través de una imagen maliciosa (bug en Pillow o ffmpeg), no tendrá root dentro del contenedor. No rompe nada: la API no escribe en disco y el servidor de FFmpeg solo usa `/tmp`, que es escribible por cualquier usuario. |
| 6 | Mover las dependencias a un `requirements.txt` con versiones fijas |  Aceptada | Builds reproducibles (hoy y dentro de un mes se instala lo mismo) y la lista de dependencias queda en un solo sitio que también sirve para instalar en local. |
| 7 | Copiar `requirements.txt` antes que el código y dejar al final lo que cambia más (`practice1.py`, `tests/`) | Aceptada | Al cambiar el código no se reinstalan las dependencias: la capa de `pip install` se reutiliza de la caché y el build pasa de minutos a segundos. |
| 8 | Añadir un `.dockerignore` en la raíz (`.git`, `S2/`, `__pycache__`, imágenes, `.pytest_cache`...) | Aceptada | El contexto de build es la raíz del repo y se enviaban unos 100 MB (con `.git`) al daemon en cada build. No cambia el tamaño final de la imagen, pero el build es más rápido y evita copiar cosas por error. |
| 9 | Secretos dentro de la imagen |  Rechazada (no aplica) | No tenemos secretos: no hay contraseñas, tokens ni `.env`. `FFMPEG_SERVICE_URL` es configuración, no un secreto, y está bien como variable de entorno en el compose. |
| 10 | Sacar `pytest`, `pytest-cov` y `tests/` de la imagen de producción (multi-stage o requirements de desarrollo) |  Rechazada | El enunciado del ejercicio 7 pide ejecutar los tests con `docker compose run api pytest`, así que tienen que estar dentro de la imagen de la API. Pesan muy poco comparado con numpy/scipy. |
| 11 | Añadir `healthcheck` a la API en el compose (`/health`) |  Aceptada | Ya tenemos el endpoint `/health` y el contenedor de FFmpeg ya tiene healthcheck; así Docker también sabe si la API está viva. |
| 12 | Añadir `restart: unless-stopped` |  Rechazada | Es un proyecto de práctica que se levanta a mano con `docker compose up`; si un contenedor se cae preferimos verlo y ver el error, no que se reinicie solo y lo esconda. |
| 13 | Limitar CPU y memoria del contenedor de FFmpeg (`deploy.resources.limits`) |  Aceptada | Un `/battle` con una imagen enorme lanza muchos procesos de ffmpeg y puede comerse toda la máquina. Con límites, el problema se queda en ese contenedor. Está relacionado con el ejercicio 10 (ataques). |
| 14 | `ENV PYTHONDONTWRITEBYTECODE=1` y `PYTHONUNBUFFERED=1` |  Aceptada | No se generan `.pyc` dentro del contenedor y los logs salen al momento en `docker compose logs`. Coste cero. |
| 15 | Fijar la versión del paquete `ffmpeg` en `apt-get install` |  Rechazada | En Debian las versiones exactas desaparecen de los repositorios con las actualizaciones de seguridad y el build acabaría fallando. La imagen base `python:3.11-slim` ya fija la versión de Debian. |
| 16 | Actualizar el comentario "dependencies used by the four API endpoints" |  Aceptada | Está desactualizado: la API ya tiene más de cuatro endpoints. |

## Resumen

- **Aceptadas (9):** 1, 5, 6, 7, 8, 11, 13, 14, 16.
- **Rechazadas (7):** 2, 3, 4, 9, 10, 12, 15.

El cambio que más afecta al tamaño es quitar el vídeo (1). El resto mejora la seguridad (5, 13), la reproducibilidad (6) y la velocidad del build (7, 8). Rechazamos Alpine, quitar scipy y sacar pytest porque romperían el proyecto o el enunciado.
