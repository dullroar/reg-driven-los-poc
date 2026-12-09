# Files of the demonstration image

Step `r01-container-files` made this record. The container audit found that the image did not have files that the product reads at run time.

## What the image has

| Files in the image | Why the product needs them |
| --- | --- |
| `src/` | The product. `scripts/trace.py` also reads the `implements` markers there. |
| `data/` | The catalog, the parameters, the rule tables, the seed data and the demonstration portfolio. |
| `docs/spec/` | The specification text and `deferred.csv`. |
| `docs/institution/` | The decisions of the institution. |
| `docs/job-aids/` | The help pages (`LOS_DOCS_DIR`). The rest of `docs/` was in the image before this step. |
| `scripts/trace.py` | `src/los/operations/spec.py` loads it as a module. Rule titles and requirement pages come from it. No other script is in the image. |
| `tests/**/*.py` | `scripts/trace.py` reads the `spec` markers there. The page of a requirement shows the tests. Other files in `tests/` are not in the image. |

The image has no test dependency. It runs no test.

## How the product reports an absent file

- `/healthz` gives status 503 when the trace script or the specification cannot load, or when `deferred.csv`, `decisions.csv` or `tests/` is absent.
- `names.resolve` raises `SpecificationFilesMissing` for a requirement title. It does not give the text "Not found".
- The trace operations give 404 with the same message as before.

## How to check

`tests/test_container_context.py` finds the paths in the source and reads `Dockerfile.demo` and `.dockerignore`. It does not start Docker. The orchestrator must build the image and run the walks against it.
