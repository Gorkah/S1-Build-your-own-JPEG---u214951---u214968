# Evaluación del comportamiento del agente

## Alcance

Este documento describe los problemas encontrados durante las tareas de desarrollo y refactorización del proyecto. Se separan los fallos de implementación, los bloqueos del entorno y las regresiones detectadas durante las pruebas. No se asigna un commit a un problema si el cambio no llegó a confirmarse en Git.

## Caso concreto: refactorización de la API

La refactorización necesitó **7 iteraciones principales**:

1. Se midió la versión inicial: 85 tests de `practice1` pasaban y la cobertura total era del 61%.
2. Se separaron configuración, modelos, validación de uploads e imágenes en `practice1/api/`.
3. La primera ejecución de la suite de Practice 1 pasó: 85 tests correctos.
4. Al ejecutar también S1, aparecieron 3 fallos existentes en la compatibilidad de `first_seminar.py`: los tests intentaban parchear `first_seminar.subprocess`, pero el facade no exponía ese módulo.
5. Se añadió la importación compatible de `subprocess`; la suite de S1 pasó de 84 correctos y 3 fallos a **87 correctos**.
6. Se detectó duplicación entre `_ffmpeg_transform()` y `_ffmpeg_json()` y se unificó el transporte en `_ffmpeg_request()`.
7. Se ejecutó la validación final: **85 tests de Practice 1 y 87 tests de S1 correctos**, sin cambios en los contratos de los endpoints.

El caso muestra una regresión concreta introducida por el proceso de prueba, no por el comportamiento de la API: al cambiar el contexto de ejecución y cargar las dos suites juntas, se descubrió una incompatibilidad del facade que no estaba cubierta por la suite aislada de Practice 1. La solución fue pequeña, compatible y quedó verificada por los tests de S1.

Los cambios de esta refactorización se confirmaron después en el commit `25b4d45`.

## Iteraciones y fallos encontrados

### 1. Copia incorrecta en Dockerfile

Durante la primera construcción de la API se utilizó `COPY S1/services ./S1/services` desde un contexto que no contenía esa ruta. Docker devolvió `"/S1/services": not found`. El problema se resolvió corrigiendo el contexto y la ruta de copia.

**Tipo:** error de rutas de build.  

### 2. Error 500 en `/image/resize`

El endpoint de resize fue el único que no funcionaba inicialmente. El fallo se aisló revisando la comunicación con el contenedor FFmpeg y la validación del archivo. Se corrigió el flujo hasta que el endpoint quedó operativo en `/docs`.

**Tipo:** fallo funcional detectado mediante prueba manual.  


### 3. Conflicto al ejecutar el contenedor

Se intentó crear un contenedor llamado `practice1-api` cuando ya existía otro con ese nombre. Docker devolvió `Conflict`. La solución fue detener/eliminar el contenedor anterior o reutilizarlo antes de volver a ejecutar `docker run`.

**Tipo:** problema de ciclo de vida del entorno, no de código.  

### 4. Endpoint `/battle` ausente en la documentación

Después de implementar el endpoint se detectó que no aparecía en Swagger. El problema se relacionó con el despliegue de una versión anterior de la API y se resolvió actualizando la aplicación que estaba ejecutándose y verificando de nuevo `/docs`.

**Tipo:** desfase entre código desplegado y código revisado.  

### 5. Validación incompleta de vídeos

El issue #1 identificó que `/video/info` y `/video/tracks` usaban `file.read()` directamente en lugar de `_read_video_upload()`. El agente preparó el commit `0b63dd3` (`Validate all uploaded video endpoints`) con la solución y tests para archivos vacíos y demasiado grandes. Al principio la rama no se pudo publicar porque el gestor de credenciales de Git no pudo autenticarse contra GitHub. Más tarde se publicó, se actualizó con `main` y se abrió la PR #2, que fue revisada por otra IA y mergeada (ver `practice2/ex7_log.md`).

**Tipo:** defecto de validación y bloqueo de publicación.  
**Commit asociado:** `0b63dd3`, PR #2.

### 6. Instalación de herramientas de métricas

El entorno no tenía `pytest`, `radon` ni `cloc`. La instalación inicial de las dependencias falló porque Python 3.14 intentó compilar NumPy 2.2.6 sin compilador C disponible. Se resolvió usando paquetes binarios compatibles y un entorno virtual local.

`cloc` tampoco pudo ejecutarse porque la distribución utilizada depende de Perl, que no estaba instalado. La comparación documentada usa una clasificación equivalente de líneas de código, comentarios y líneas vacías, y lo indica explícitamente en `REFACTOR_COMPARISON.md`.

**Tipo:** limitación del entorno de medición.  

### 7. Build de Docker bloqueado

La ejecución de `docker compose build api` falló con `Access is denied` al intentar acceder a `.docker/buildx/.lock`. No se trató de un error del Dockerfile ni del código refactorizado. Se pudo validar `docker compose config`, la sintaxis Python y las suites locales, pero no se pudo repetir el build de la imagen en ese entorno concreto.

**Tipo:** bloqueo de Docker Desktop.  

### 8. Artefactos de compilación modificados

Las ejecuciones de `py_compile` modificaron archivos `.pyc` que ya estaban versionados. El problema se detectó con `git status` y los artefactos se restauraron al contenido original antes de finalizar. Este caso muestra que la verificación debe incluir siempre una revisión del estado del repositorio.

**Tipo:** contaminación accidental del working tree.  

## Historial de soluciones relacionadas

El historial ya contiene varias correcciones previas de robustez de la API:

| Commit | Solución |
|---|---|
| `0b50bec` | Límite de tamaño de subida, límite de píxeles y validación de imágenes |
| `32eada4` | Manejo de `DecompressionBombError` con respuesta 413 |
| `7fd6cac` | Límites y rechazo de valores no finitos en resize |
| `9a89981` | Rechazo de canales RGB `NaN` e infinitos |
| `46d205f` | PSNR `null` para imágenes sin pérdida |
| `68449e5` | Límite de trabajos concurrentes de FFmpeg |
| `0b63dd3` | Validación común de vídeos (PR #2, mergeada) |

## Resultado final de la evaluación

El comportamiento fue efectivo para detectar y corregir regresiones cuando se ejecutaron las suites completas, pero hubo varios puntos mejorables:

- se dependió inicialmente de comprobaciones manuales para detectar algunos problemas de despliegue;
- se intentó usar una herramienta (`cloc`) sin comprobar antes su dependencia de Perl;
- la primera prueba conjunta reveló tarde la incompatibilidad del facade de S1;
- la publicación de la rama quedó bloqueada al principio por autenticación de Git (se resolvió después con la PR #2);
- fue necesario limpiar archivos `.pyc` generados por las comprobaciones.

La versión final de la refactorización queda verificada funcionalmente y confirmada en `25b4d45`.

## Segundo agente: Devin (ejercicios 2–5 y 7)

El otro miembro del equipo usó Devin (Claude Opus como agente principal) para los ejercicios 2, 3, 4, 5 y la parte de review del 7. Estos son los casos reales, con su commit o log.

### Iteraciones por ejercicio

| Ejercicio | Iteraciones hasta el resultado final | Commit |
|---|---|---|
| 2 · Conversor de códecs | 2: la primera prueba real falló en H.265/AV1 | `48bfbf3` |
| 3 · Codec Wars | 2: hubo que repetir el VMAF de VP8/VP9 | `d9914d6` |
| 4 · Encoding ladder | 3: fallo de ffprobe y después el bitrate | `cc2f1ee`, `d2f8086` |
| 5 · HLS | 3: `BANDWIDTH` erróneo y después recuperación del código perdido | `10ed52f` |

### Dónde falló

#### 1. Solo descubrió el problema del audio al probar con el vídeo real (ej. 2)

Los tests con mocks pasaban, pero la primera conversión real a H.265 y AV1 devolvió 400: el audio de BBB tiene 6 canales sin layout estándar y el codificador AAC lo rechaza. Se arregló con `-ac 2`. **Lección:** los mocks no detectan fallos de FFmpeg; hace falta siempre una prueba real.

#### 2. Dio por bueno un resultado incorrecto (ej. 3)

La primera tabla de Codec Wars tenía VP9 a 2000 kbps con VMAF 78,8 y VP8/VP9 con mínimos de 0,0. El agente entregó la tabla sin cuestionarla. Al revisar los datos frame a frame vimos que uno de cada tres frames de los WebM puntuaba ~0. La causa: WebM redondea los timestamps a milisegundos y libvmaf emparejaba frames que no correspondían. Tras emparejar por índice de frame, VP9 subió a 93,8, y H.265/AV1 quedaron exactamente igual, lo que confirmó el diagnóstico. **Es el fallo más grave:** sin revisión humana, la conclusión del ejercicio habría sido falsa.

#### 3. Bitrate fuera del objetivo (ej. 4)

El límite inicial (`-maxrate` 1,5×) dejaba que el vídeo superara el objetivo entre un 15 y un 29 %. Se bajó a 1,1× y quedó entre un 0 y un 8 % por debajo (`d2f8086`).

#### 4. Un error de cálculo que hacía inútil el cambio de calidad (ej. 5)

La playlist maestra anunciaba 57,8 Mbps para 1080p (la media real era 4,4 Mbps), porque el último segmento dura un solo frame (0,033 s) y el pico se calculaba dividiendo por esa duración. Con ese valor, hls.js casi nunca habría elegido 1080p. Se detectó al revisar el `master.m3u8` a mano, no con los tests.

#### 5. Afirmó cosas que no había comprobado

- En la justificación del ladder (ej. 4) escribió «H.264 needs roughly double» y que los bitrates seguían las recomendaciones de Apple. Ninguna de las dos cosas se había medido. Las quitamos del log.
- En la descripción de la PR #2 escribió «Implemented by an AI agent (Codex)» sin saber qué agente había hecho el commit. Lo detectamos y lo corregimos a «an AI agent».
- Al dar la desviación del bitrate del ladder dio primero un rango correcto (15–29 %) y después se «corrigió» a 12–29 % con una cuenta equivocada: (5324 − 128) / 4500 = 1,155, es decir, un 15 %. El log final mantiene el valor correcto.

#### 6. Dejó el trabajo sin commit (ej. 5)

El agente terminó los ejercicios 2–5 sin hacer commit, porque se le había pedido no hacerlo. Un `discard changes` accidental borró el ejercicio 5. El agente lo recuperó de las imágenes Docker construidas el día anterior y lo adaptó a la refactorización del compañero. Desde entonces hace un commit por paso.

#### 7. Ejecutó una acción que no quería (ej. 3)

Para ver la ayuda del script de Codec Wars ejecutó `codec_wars.py --help`, pero el script no tenía `argparse` y lanzó una codificación real. No hubo daños, porque el resultado era idéntico, pero gastó tiempo de CPU.

### Dónde brilló

- **Recuperación del ejercicio 5:** encontró que las imágenes Docker aún tenían el código, lo extrajo sin tocar el repo y lo integró en la nueva estructura de `practice1/api/` (`10ed52f`).
- **Reutilización de código:** `build_encode_args()` sirve para el conversor, el ladder y el HLS sin duplicar la tabla de códecs (`cc2f1ee`).
- **Seguridad sin que se lo pidieran:** limpió los nombres de archivo subidos (`../../etc/passwd.mp4` → `passwd_vp8.webm`) y validó los nombres al descomprimir el ZIP del HLS.
- **Verificación con datos:** comprobó que los keyframes caían cada 2 s exactos en las cuatro calidades y que los frames de VMAF coincidían (600/600).

### Conclusión

El agente programa rápido y bien cuando la tarea está clara, pero **no cuestiona sus propios resultados**: los dos peores fallos (VMAF y `BANDWIDTH`) producían números plausibles y solo se detectaron revisando los datos a mano. Los tests con mocks dieron una falsa sensación de seguridad en los casos que dependían de FFmpeg real.
