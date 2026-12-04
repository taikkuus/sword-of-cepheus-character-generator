# Development and verification

Use Python 3.12, Node only if you want the JavaScript syntax check, and Docker Compose for container checks. For the combined app:

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt playwright==1.65.2
python -m playwright install chromium
python -m uvicorn app.main:app --host 127.0.0.1 --port 2026 --reload
```

The combined app exposes inherited Traveller routes at the root. Use `/soc2` for Fantasy Lifepath. Keep the combined server local, including when testing legacy files. Set `SOC2_SAVE_DIR` to a private path to override the development legacy directory. Use `app.fantasy:app` with `requirements-fantasy.txt` for the standalone service.

```sh
python -m pytest -q
python tests/smoke_all_careers.py
python -m tests.soc2_browser_smoke
python -m tests.soc2_persistence_smoke
python -m tests.fantasy_release_smoke
docker build -f Dockerfile.fantasy -t fantasy-lifepath:local .
docker run --read-only --network none --cap-drop ALL --rm --entrypoint python -i fantasy-lifepath:local - < tests/soc2_container_smoke.py
```

Install Chromium dependencies using Playwright’s platform instructions. Set `CHROMIUM_PATH` to use an already installed compatible browser, or leave it unset for Playwright’s bundled Chromium. `SOC2_SCREENSHOTS` points browser screenshots at a local output directory. Tests generate their own ordinary saves, use isolated temporary directories and require no rulebook PDFs or personal saves. CI runs the full pytest suite once, then the Traveller and browser entry points separately. [Verification workflow](../.github/workflows/verify.yml)

Use the shared game rules and finite action journal whenever adding a mechanic. Record sources and decisions, and test old saves before introducing a new rules profile. [Repository guidance](../AGENTS.md)
