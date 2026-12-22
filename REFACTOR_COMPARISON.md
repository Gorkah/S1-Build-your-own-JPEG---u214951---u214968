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

Measurements compare the commit before the refactor (`25b4d45~1`) with the refactor commit (`25b4d45`).

### `git diff --stat 25b4d45~1 25b4d45`

```text
 REFACTOR_COMPARISON.md    |  74 ++++++++++++++++++++++++
 S1/first_seminar.py       |   2 +
 practice1/Dockerfile      |   1 +
 practice1/api/__init__.py |   1 +
 practice1/api/images.py   |  13 +++++
 practice1/api/models.py   |  38 ++++++++++++
 practice1/api/settings.py |  44 ++++++++++++++
 practice1/api/uploads.py  |  49 ++++++++++++++++
 practice1/practice1.py    | 143 ++++++++++++----------------------------------
 9 files changed, 260 insertions(+), 105 deletions(-)
```

### Lines of code (`cloc`)

Measured with the official `cloc` (Docker image `aldanial/cloc`, Python only), on a `git archive` of each commit.

| Scope | Version | Files | Code | Blank | Comments |
|---|---|---:|---:|---:|---:|
| `practice1` production (no tests) | Before | 2 | 901 | 117 | 20 |
| `practice1` production (no tests) | After | 7 | 940 | 148 | 28 |
| `practice1` + `S1` + `practice2` Python | Before | 26 | 2,491 | 555 | 166 |
| `practice1` + `S1` + `practice2` Python | After | 31 | 2,531 | 587 | 174 |

The code grows by about 4 % (+39 lines in `practice1`): the API was split into five focused modules instead of one file, which adds imports and module headers. The main file `practice1.py` drops from 419 to 352 physical lines.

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
