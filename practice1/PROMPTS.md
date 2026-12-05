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

**Verificación:** `curl -F file=@S1/ex4/mamut.png -F target_size=20000 http://localhost:8000/battle` devuelve 200 con tamaño, PSNR y SSIM de cada códec. JPEG2000 se acerca al tamaño pedido (20.043 B) y JPEG no llega (53.688 B incluso con la peor calidad), lo cual es coherente con el S1.

---

## Ejercicio 7 – Tests

**Prompt**

> Tengo una API FastAPI en practice1/practice1.py (objeto `app`) con estos endpoints:
> GET /health, POST /color/rgb-to-yuv, POST /image/resize, POST /image/chroma, POST /jpeg/encode y POST /battle.
> Los endpoints /image/resize, /image/chroma y /battle llaman a otro contenedor de FFmpeg a través de las funciones `_ffmpeg_transform` y `_ffmpeg_json`.
>
> Quiero que:
> 1. Generes tests con pytest y TestClient para cada endpoint, en la carpeta practice1/tests/.
> 2. Crees las imágenes de prueba en memoria con Pillow (no quiero subir imágenes al repo).
> 3. Simules el contenedor de FFmpeg con monkeypatch para que los tests funcionen sin él.
> 4. Pruebes casos correctos y también errores (valores fuera de rango, archivo que no es imagen...).
> 5. Me digas qué cambiar en el Dockerfile y en docker-compose.yml para ejecutarlos con: docker compose run api pytest --cov=practice1
> 6. La cobertura sea de al menos el 70%.
>
> Explícame brevemente qué comprueba cada test.

**Verificación:** `docker compose run --rm api pytest --cov=practice1` → 33 tests OK, 94 % de cobertura (captura `Screenshot_9.png`).

**Arreglos a mano / problemas encontrados**

- `practice1.py` calculaba `VIDEO_PATH` con `next(...)` al importar y fallaba con `StopIteration` si no existía el vídeo del S2, así que ningún test podía importar la app. Se cambió a `next(..., None)` y los endpoints de vídeo devuelven 503.
- Test de la IA revisado: <!-- TODO: describir aquí el test que estaba mal y cómo lo arreglamos -->

---

## Ejercicio 8 – README + arquitectura

**Prompt**

> Genera un diagrama de arquitectura en Mermaid a partir de practice1/practice1.py, practice1/docker-compose.yml y practice1/ffmpeg/server.py, y escribe un README con qué hace, cómo ejecutarlo y ejemplos de curl para cada endpoint.

**Verificación:** comparamos el diagrama con el código. El esquema del enunciado usa un volumen compartido `/data`, pero nosotros no tenemos volumen: la API envía la imagen por HTTP al contenedor de FFmpeg, así que el diagrama tenía que mostrar HTTP y no un volumen. Probamos todos los `curl` del README contra `docker compose up`.

---

## Ejercicio 9 – AI review de la infraestructura

**Prompt 1 – revisión**

> Te paso mis dos Dockerfiles (practice1/Dockerfile y practice1/ffmpeg/Dockerfile) y mi practice1/docker-compose.yml.
>
> Revísalos y dime qué mejorarías en estos puntos:
> 1. Tamaño de las imágenes.
> 2. Si los contenedores se ejecutan como root.
> 3. Caché de capas (orden de las instrucciones, requirements.txt...).
> 4. Secretos o datos que no deberían estar dentro de la imagen.
> 5. Cualquier otra mala práctica que veas.
>
> Para cada sugerencia explica el problema, cómo se arregla y qué gano.
> No cambies nada todavía, solo dame la lista en formato tabla lista para poner si lo aprobamos o rechazamos y la justificación.

Con la lista, decidimos nosotros qué aceptar y qué rechazar (ver `AI_REVIEW.md`).

**Prompt 2 – aplicar**

> Aplica todo lo que sea aceptado en el review.

**Verificación:** `docker compose build` y `docker images` (API 558 MB, FFmpeg 815 MB), `docker compose exec api whoami` → `appuser`, y los tests siguen pasando dentro de Docker.

**Arreglos a mano / decisiones**

- La IA propuso quitar `scipy` para reducir tamaño; lo rechazamos porque `S1/services/jpeg_block_codec.py` lo usa para la DCT.
- Al pasar a usuario no root, `/app` tenía que ser del usuario `appuser` para que pytest y coverage pudieran escribir sus archivos.

---

## Ejercicio 10 – AI como atacante

**Prompt 1 – ataques**

> Tengo una API FastAPI en practice1/practice1.py que se ejecuta con docker compose (contenedor api en el puerto 8000 y contenedor ffmpeg con un servidor HTTP en practice1/ffmpeg/server.py).
>
> Quiero que actúes como atacante e intentes romper la API. Prueba por ejemplo:
> 1. Archivos enormes.
> 2. Imágenes corruptas o archivos que no son imágenes.
> 3. Nombres de archivo peligrosos como ../../etc/passwd.
> 4. Muchas peticiones a la vez (por ejemplo 100 a /battle).
> 5. Valores extremos en los parámetros (factor, quality, target_size...).
> 6. Cualquier otro ataque que se te ocurra.
>
> Para cada ataque:
> - Pruébalo de verdad contra los contenedores levantados.
> - Dime si ha funcionado o no y qué ha pasado.
> - Si ha funcionado, propón un arreglo sencillo.
>
> No arregles nada todavía. Dame el resultado en una tabla en AI_ATTACKS.md (créalo si no existe) con las columnas:
> ataque | ¿ha funcionado? | arreglo propuesto | ¿se implementa? | justificación
> Las dos últimas columnas déjalas libres para que elijamos si implementar o no el arreglo y la justificación.

Después rellenamos nosotros las columnas «¿Se implementa?» y «Justificación» en `AI_ATTACKS.md`.

**Prompt 2 – arreglos**

> Ahora arregla los cambios y por cada arreglo un commit, como sale en la presentación de la practice1.

**Verificación:** cada arreglo tiene su test (51 tests, 92 % de cobertura, también en Docker) y repetimos los ataques contra los contenedores reconstruidos; los resultados y el enlace a cada commit están en `AI_ATTACKS.md`.

**Arreglos a mano / problemas encontrados**

- Con solo `allow_inf_nan=False`, enviar `{"rgb":[NaN,0,0]}` daba 500 en vez de 422 (el mensaje de error incluía el `NaN` y no se podía convertir a JSON). Se añadió un validador previo que rechaza los valores no finitos.

---

## Arreglos manuales y decisiones generales

- Corregimos el parámetro de Pillow `resampling` → `resample` después de que la primera petición a `/image/resize` devolviera un 500.
- El contexto de build de Docker es la raíz del repo para que estén disponibles tanto `practice1/` como `S1/services/`.
- Añadimos `python-multipart` para la subida de archivos y `httpx` para las llamadas de la API al contenedor de FFmpeg.
- Añadimos un pequeño servidor HTTP en el contenedor de FFmpeg, porque el contenedor solo con `ffmpeg -version` no ofrecía ninguna forma de pedirle operaciones.
- `/battle` es una búsqueda de parámetros: JPEG prueba calidades de FFmpeg de 2 a 31 y JPEG2000 varios `layer_rates`; para cada códec se queda con el resultado más cercano a `target_size` y calcula PSNR y SSIM contra la imagen original.
- Corregimos el tamaño del croma en 4:2:0 para que se divida a la mitad tanto el ancho como el alto.
