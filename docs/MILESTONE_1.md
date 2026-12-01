# Milestone 1 · Human Barbarian

Run from the repository root with Python 3.12.

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 3000 --reload
```

Open `http://127.0.0.1:3000/soc2`. The inherited Traveller app remains at `/`. The existing Compose image also serves `/soc2` on its configured host port (2026 by default). The fantasy page requires no account, API key or external runtime services.

The local server writes fantasy snapshots to ignored `data/soc2/saves/` by default. Set `SOC2_SAVE_DIR` to use a different directory. Browser autosave remembers local character IDs, with a Resume menu and an explicit New character action. JSON export includes the snapshot and its action journal. Import validates the ruleset and replays recorded die faces to check state integrity before saving an independent copy. Back up the save directory or export JSON before moving to another machine. The file store targets a local Linux or macOS server (POSIX file locking) and assumes trusted local users.

## Implementation and source coverage

- `app/data/soc2/barbarian.json` defines the six backgrounds, career lists, 11 Barbarian events, 44 shared events, material and gold tables, package and eight traits. The data carries handoff source references for the 2024 second edition and printed page ranges.
- `app/engine/soc2.py` applies validated effects and stores continuations for events, injuries, aging and material choices. It owns progression, trait eligibility, the benefit ledger and final skill checks. Scope decisions and page ranges for characteristics, terms, event checks, aging, injury and finalization are in [RULE_DECISIONS.md](RULE_DECISIONS.md).
- `app/soc2.py` serves creation, action, resume and import/export APIs. Per-character locks and atomic replacement protect revisions and command receipts. An identical retry returns its original result without consulting production RNG. Stale commands and reused IDs with changed payloads fail. Tests override the dice dependency with scripted faces.
- `app/templates/soc2.html` reuses the inherited three-column layout. The JavaScript displays server-authorized actions, the persistent character summary and the chronological log. On narrow screens the active step appears first.

## Checks

```sh
.venv/bin/python -m pytest -q
.venv/bin/python tests/smoke_all_careers.py
```

For the end-to-end browser check, install Playwright in the test environment and use a local Chromium browser.

```sh
PYTHONPATH=. CHROMIUM_PATH=/usr/bin/chromium .venv/bin/python tests/soc2_browser_smoke.py
```

The browser script starts a temporary loopback server with scripted dice and isolated saves, then exercises creation, reload at a pending choice, retirement, the final sheet, new-character reset, resume, export and import at two viewport widths.

Verified in the milestone workspace with Python 3.12. The inherited baseline was 1,026 pytest passes. The full suite finished with 1,112 passes, including 86 fantasy cases, and two inherited Starlette deprecation warnings. The inherited career smoke passed 514 paths with zero failures before and after. The scripted Chromium flow passed at 1280×900 and 390×844. Compose configuration passed. A local image build used a temporary BuildKit CA mount for Cloud TLS trust. The fantasy page, creation and saved-state retrieval passed inside the resulting container with networking disabled.

The release gate is rule-content license and attribution review against the source notices. The handoff supports implementation and testing, and the milestone does not include redistributing the source books.
