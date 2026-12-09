# Record: step a01-setup (operator)

done-on: 2026-12-07

## What the operator added

- **The browser tool.** Dependency group `shots` in `pyproject.toml`, with `playwright>=1.49`. `shots` is in `default-groups`. `uv.lock` resolves `playwright` 1.65.3 (with `greenlet` 3.5.6). The browser Chromium (build 1255, version 159.0.8154.6) is installed on the computer of the orchestrator with `python3 scripts/dev.py run -- python -m playwright install chromium`. A headless launch was tested and works. The CI workflow does not install a browser. No test of `python3 scripts/dev.py check` starts a browser.
- **The Swagger files.** `swagger-ui-dist` 5.36.0 (license Apache-2.0), from the npm registry. The sha512 integrity of the package was checked at download. The files are in `src/los/web/static/vendor/swagger-ui/`. `VERSION.txt` gives the version, the source address and the integrity. The page that loads Swagger UI must set `validatorUrl: null`, else Swagger UI sends the description to another host.
- **The HMDA field list.** `plans/archive/role-pilot/reference/hmda-lar-fields.md`: the transmittal sheet (15 fields) and the loan/application register (110 fields), in file order. Source: the FFIEC "2027 FIG (Filing Instructions Guide)", version 1.0, November 2026, `https://ffiec.cfpb.gov/documentation/fig/2027/overview`, read on 2026-12-07. The tables were parsed from the page by a script, not typed. The edit rules (FIG section 5) are not in the file.

- **A false positive of the secret guard.** The guard reads a function name (the mutual TLS renderer) in `swagger-ui-bundle.js` as an npm token. The finding was reviewed and added to `.secret-guard-allow` with its fingerprint and reason.

## Checks

- `python3 scripts/dev.py check`: lint passed, 1913 tests passed (2026-12-07).
- `python3 scripts/check_context.py`: passed (2026-12-07).
