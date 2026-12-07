---
gist: "Read me when: you add or change an operation, its path, its roles, its body fields or its summary."
---

# The API documents stay current

The API description is in three places:

1. The served document, `GET /api/v1/openapi.json` (Swagger page `/api/docs`). It comes from the registry, thus it is always current. The code is `src/los/api/openapi.py`.
2. The file `docs/openapi.json`. It is a copy.
3. The table of operations in `docs/api.md`, between two marker comments. It is a copy.

One command makes the two copies:

```bash
python3 scripts/dev.py run -- python scripts/gen_api_docs.py
```

The check command writes nothing and fails when a copy is stale:

```bash
python3 scripts/dev.py run -- python scripts/gen_api_docs.py --check
```

Rule for a plan step: change the two copies only when the step names them in `touches`. If it does not, the last step of the plan makes them current.

For a new operation, also look at `src/los/api/openapi.py`:

- Add a row to `QUERY` when the handler reads a query value.
- Add a row to `EXAMPLES` when it has body fields. Without a row, the example comes from the type names.
- Add a row to `PATH_PARAMETERS` for a new name in a path.

The docstring of the handler is in the description. An error that it names (for example 403 `control`) is in the error answers.
