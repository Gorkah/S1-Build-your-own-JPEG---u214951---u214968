# Refactor comparison

## Scope

The refactor keeps the public FastAPI module (`practice1/practice1.py`) and all
existing routes unchanged. Internal responsibilities were split into
`practice1/api/`:

- `settings.py`: paths, environment configuration and CORS origins.
- `models.py`: Pydantic request/response models.
- `uploads.py`: image/video upload validation and safe filenames.
- `images.py`: image serialization helpers.

The FFmpeg request path was also deduplicated into one internal request helper.
The Dockerfile now copies the new package into the API image. `S1/first_seminar.py`
also exposes the shared `subprocess` module so its existing compatibility tests
can patch FFmpeg calls correctly.

## Measurements

Measurements were taken on the Python files in `practice1`, `S1` and
`practice2`, excluding virtual environments, caches and generated media. The
line categories use the same blank/comment/code classification as `cloc`.
The official `cloc` executable could not run in this Windows environment because
its Perl runtime is not installed, so the counts below were produced with the
same categories and recorded explicitly rather than hiding that limitation.

| Scope | Version | Files | Code | Blank | Comments | Total |
|---|---:|---:|---:|---:|---:|---:|
| `practice1` production | Before | 2 | 910 | 117 | 11 | 1,038 |
| `practice1` production | After | 7 | 959 | 148 | 9 | 1,116 |
| All selected project Python | Before | 26 | 2,628 | 555 | 29 | 3,212 |
| All selected project Python | After | 31 | 2,678 | 587 | 27 | 3,292 |

The small increase is intentional: the API gained five focused modules instead
of keeping configuration, validation and serialization in one file. The main
facade itself fell from 419 to 352 physical lines.

### Test coverage

Using `coverage run --branch -m pytest practice1/tests`:

| Metric | Before | After |
|---|---:|---:|
| Tests | 85 passed | 85 passed |
| Total coverage | 61% | 63% |
| Main API module | 93% | 97% |

The total includes the FFmpeg adapter, whose subprocess-heavy paths are mostly
integration-tested and therefore remain low in unit coverage. The complete S1
suite also passes: **87 passed**.

### Complexity (`radon cc`)

| Scope | Version | Blocks | Average CC | Maximum CC |
|---|---:|---:|---:|---:|
| `practice1/practice1.py` | Before | 28 | 2.18 | 6 |
| `practice1/practice1.py` | After | 25 | 1.52 | 6 |
| All selected project Python | Before | 222 | 2.86 | 22 |
| All selected project Python | After | 231 | 2.80 | 22 |

The facade's summed complexity decreased from 61 to 38. Project-wide maximum
complexity is unchanged because it belongs to the existing FFmpeg dispatcher;
the refactor did not alter its behavior.

`radon mi` for the main API module improved from **28.38 (A)** to
**32.97 (A)**.

## Verification

- `practice1/tests`: 85 passed.
- `S1/tests`: 87 passed.
- `git diff --check`: clean.
- Python syntax compilation: clean for the refactored API files.
