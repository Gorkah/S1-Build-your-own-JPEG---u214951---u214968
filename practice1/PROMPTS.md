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

# Prompt 9 - review
Ejercicio 9 – Revisión de la infraestructura.

Te paso mis dos Dockerfiles (practice1/Dockerfile y practice1/ffmpeg/Dockerfile)
y mi practice1/docker-compose.yml.

Revísalos y dime qué mejorarías en estos puntos:

Tamaño de las imágenes.
Si los contenedores se ejecutan como root.
Caché de capas (orden de las instrucciones, requirements.txt...).
Secretos o datos que no deberían estar dentro de la imagen.
Cualquier otra mala práctica que veas.
Para cada sugerencia explica el problema, cómo se arregla y qué gano.
No cambies nada todavía, solo dame la lista en formato tabla listo para poner si lo aprobamos y rechazamos y la justificación.



Una vez hizo el review rellenamos los campos y pedimos a la IA que implemente las sugerencias que hemos aceptado.


#Prompt 10 IA ATTACKER
 
Tengo una API FastAPI en practice1/practice1.py que se ejecuta con docker compose
(contenedor api en el puerto 8000 y contenedor ffmpeg con un servidor HTTP en
practice1/ffmpeg/server.py).
 
Quiero que actúes como atacante e intentes romper la API. Prueba por ejemplo:
1. Archivos enormes.
2. Imágenes corruptas o archivos que no son imágenes.
3. Nombres de archivo peligrosos como ../../etc/passwd.
4. Muchas peticiones a la vez (por ejemplo 100 a /battle).
5. Valores extremos en los parámetros (factor, quality, target_size...).
6. Cualquier otro ataque que se te ocurra.
 
Para cada ataque:
- Pruébalo de verdad contra los contenedores levantados.
- Dime si ha funcionado o no y qué ha pasado.
- Si ha funcionado, propón un arreglo sencillo.
 
No arregles nada todavía. Dame el resultado en una tabla con las columnas en AI_ATTACKS.md crealo en caso que no exista:
ataque | ¿ha funcionado? | arreglo propuesto | ¿se implementa? | justificación
las dos ultimas columnas libres para que elijamos si implementar o no el arreglo y la justificación



-Cuando pusimos en ia_attack.md nuestro resultado. Apuntamos a ese md pidiendole a la IA que hiciera un commit por cada fix. 