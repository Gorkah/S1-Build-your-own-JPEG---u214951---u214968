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

Los cambios de esta refactorización siguen **sin commit** en el momento de crear este informe. Por tanto, no existe todavía un hash asociado a la solución de este caso.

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

El issue #1 identificó que `/video/info` y `/video/tracks` usaban `file.read()` directamente en lugar de `_read_video_upload()`. Se preparó un commit local `0b63dd3` (`Validate all uploaded video endpoints`) con la solución y tests para archivos vacíos y demasiado grandes. La rama no pudo publicarse porque el gestor de credenciales local de Git no pudo autenticarse contra GitHub; por ello no llegó a crearse la pull request.

**Tipo:** defecto de validación y bloqueo de publicación.  
**Commit asociado:** `0b63dd3`, local y sin push confirmado.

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
| `0b63dd3` | Validación común de vídeos, commit local sin push confirmado |

## Resultado final de la evaluación

El comportamiento fue efectivo para detectar y corregir regresiones cuando se ejecutaron las suites completas, pero hubo varios puntos mejorables:

- se dependió inicialmente de comprobaciones manuales para detectar algunos problemas de despliegue;
- se intentó usar una herramienta (`cloc`) sin comprobar antes su dependencia de Perl;
- la primera prueba conjunta reveló tarde la incompatibilidad del facade de S1;
- la publicación de la rama quedó bloqueada por autenticación de Git y no se confirmó la pull request;
- fue necesario limpiar archivos `.pyc` generados por las comprobaciones.

La versión final de la refactorización queda verificada funcionalmente, pero los cambios permanecen locales hasta que se cree un commit y se publique la rama correspondiente.
