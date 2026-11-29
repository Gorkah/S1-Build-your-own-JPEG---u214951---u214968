First Prompt:
Act as a senior Python software engineer with expertise in image processing, JPEG, JPEG2000 and multimedia compression.
Review the entire repository, taking into account the three attached documents:
- T1: JPEG and JPEG2000 lecture slides.
- Seminar 1: Build your own JPEG assignment.

This repository is a university project developed by two Computer Engineering students. Its purpose is educational, so simplicity, readability and understanding the algorithms are more important than production-level optimization.

Perform a code review of exercises 1 to 9, considering:
- Correctness of the mathematical formulas and algorithms.
- Compliance with the seminar requirements.
- Consistency with the lecture slides.
- Potential bugs and edge cases.
- Code readability and maintainability.
- Unnecessary complexity.
- Correct use of NumPy and FFmpeg.

For every suggestion, provide:
1. The affected class, method and line of code.
2. A description of the problem.
3. The proposed improvement.
4. The technical justification.
5. Severity: critical, medium or low.
6. Whether it is a bug, an improvement or an optional recommendation.

Do not modify any existing source code. Do not replace educational implementations with external libraries unless explicitly justified.
Be critical but do not invent problems or suggest unnecessary changes. Clearly distinguish actual bugs from subjective recommendations.
Return a numbered list of suggestions so that we can manually decide whether to accept or reject each one.

## Review decisions

| Nº | Ej. | Sugerencia | Severidad | Tipo | ¿La aplicamos? (Sí/No) | Motivo |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | 9 | Corregir el acceso a `DWTCodec` y añadir la visualización de las cuatro subbandas. [Clase](first_seminar.py#L349) · [Demo](first_seminar.py#L611) | Crítica | Bug | Yes | We forgot to add the visualization of the four subbands |
| 2 | 4 | Pasar el algoritmo elegido al filtro `scale` de FFmpeg y repetir la comparación entre bicúbico y vecino más próximo. [Código](first_seminar.py#L35) | Media | Bug | yes | |
| 3 | 2 | Convertir las muestras YCbCr a coma flotante antes de restar los desplazamientos para evitar el desbordamiento de `uint8`. [Código](first_seminar.py#L20) | Media | Bug | yes | |
| 4 | 2 | Mostrar una conversión RGB → YCbCr → RGB, explicar el error de redondeo de los coeficientes y documentar el formato de entrada. [Código](first_seminar.py#L10) | Media | Mejora | Yes | |
| 5 | 9 | Documentar los comandos, tamaños, PSNR y SSIM de JPEG y JPEG2000 y añadir recortes comparables de los artefactos. [Informe](ex9/explanation.txt#L1) | Media | Mejora | Yes | We forgot to add the commands used in the report |
| 6 | 8 | Usar los mismos píxeles en gris para mini-JPEG y FFmpeg y comentar los resultados con sus respectivas unidades. [Referencia](first_seminar.py#L505) · [FFmpeg](first_seminar.py#L548) | Media | Mejora | Yes | |
| 7 | 8 | Calcular el PSNR con el mismo array de 8 bits que se guarda en el PNG. [Código](first_seminar.py#L527) | Baja | Bug | Yes | |
| 8 | 8 | Indicar si la tabla cuenta pares RLE o entradas escalares. [Código](first_seminar.py#L327) | Baja | Mejora | No | We think that is not fully necessary |
| 9 | 6 | Usar una escala de color común para comparar los coeficientes cuantizados de las tres calidades. [Código](first_seminar.py#L459) | Baja | Recomendación opcional | No | We think that is not fully necessary |
| 10 | 3 | Documentar las dimensiones, los formatos de píxel y los comandos usados para generar los archivos YUV. [Informe](ex3/explaination.txt#L1) | Baja | Recomendación opcional | No | We already documented this in the report |

## Pytest results

| Run | Total | Passed | Failed | Skipped |
| --- | ---: | ---: | ---: | ---: |
| Initial run | 87 | 83 | 4 | 0 |
| After correcting the test parser | 87 | 84 | 3 | 0 |
| After fixing input validation | 87 | 87 | 0 | 0 |

The initial run exposed an error in the AI-generated integration test. Its
parser rejected the PSNR table's trailing padding. The test now reads the
table by column and still checks the reported PSNR against an independent
calculation using the saved PNG pixels.

The next run isolated three implementation failures. Two called
`get_quantization_table()` directly with quality 0 or 101. The method divided
by zero for 0 and silently returned the quality-100 table for 101. Both
values now raise `ValueError` because the public method enforces the 1–100
range. The third case compared a 2×2 image with a 1×2 image. NumPy broadcast
the single row and the method returned 25.1205 dB. `calculate_psnr()` now
rejects different image shapes with `ValueError`.

The run after these fixes passed all 87 tests, including the real FFmpeg 9.0
integration tests. Coverage for `first_seminar.py` was 100% of statements
(299/299) and branches (62/62). All three regression cases remain in the suite.
