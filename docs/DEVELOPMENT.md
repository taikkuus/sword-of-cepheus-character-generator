# Fantasy Lifepath development

Native Python remains the authoritative implementation. Use Python 3.12 for the same native environment as CI. The pinned browser runtime uses Python 3.14.2 and its WebAssembly build of Pydantic.

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements-fantasy-dev.txt
python -m pytest -q tests/test_soc2*.py
python -m playwright install chromium firefox
python scripts/build_fantasy.py
python -m tests.soc2_static_smoke --site dist/site
```

In PowerShell, activate using `.venv\Scripts\Activate.ps1`. For the native suite, use `python -m pytest -q tests` if the shell does not expand filename wildcards in arguments. CI uses Playwright’s bundled browsers. For locally installed Chromium, set `CHROMIUM_PATH` to its executable. On Linux where OS browser libraries are missing, add `--with-deps` to the browser install.

The tests serve the emitted site from a Python standard-library static-file server. The worker is the executable rules runtime. Regression paths compare actions and save replay against native results using the same command IDs and dice. Use `--browser chromium` or `--browser firefox` to run one browser. Pass `--screenshots DIRECTORY` to capture desktop and mobile-width images.

Core state, transitions, history and tables live in `app/engine/soc2*.py` and `app/data/soc2/`. Shared validation and presentation go through `app/soc2_service.py`. Static HTML is built from the same Jinja templates as the optional HTTP service. The client calls a worker in the static site and the API in native self-hosting. IndexedDB commits stay in `app/static/js/soc2-storage.js`.

For migration and fallback testing on Linux, run `python -m tests.soc2_persistence_smoke`, `python -m tests.soc2_browser_smoke`, and `python -m tests.fantasy_release_smoke`. The harness in `tests/fantasy_dev.py` exposes private legacy file routes for local tests only. To exercise the current fallback as a user, start `python -m uvicorn app.fantasy:app --host 127.0.0.1 --port 2027 --no-access-log` and open `/soc2`. Stop the static-file server before starting Uvicorn on the same port.

The runtime manifest is the allowlist, URL and SHA-256 lock for Pyodide and its Python wheels. When updating it, compare the supported browser and ABI, collect upstream notices, run the native and browser parity suites in both browsers, and retest saves from older rules profiles. Record changed file hashes and the upstream source tag. [Architecture and measurements](BROWSER_EXECUTION.md)
