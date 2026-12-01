# Milestone 1.1 · Playtest follow-up

The fantasy route remains at `/soc2`. On Windows, start it with `docker compose up --build` from the repository root and open `http://localhost:2026/soc2`. The [Milestone 1 guide](MILESTONE_1.md) also covers Python 3.12 and the local save directory.

## Event flow

A career roll opens a review scene. It keeps the original event, nested events, roll results and applied consequences together. Checks and additional rolls require separate actions. Acknowledgment settles the term, then opens aging from the fourth completed term. Aging has its own roll, characteristic and modifier previews, and acknowledgment. Rewards have a dedicated review after spending a benefit. Dice appear in the active scene and remain in the chronological log after it closes.

The presentation layer derives mechanical previews from the existing effects and benefit tables. It also adds original event and skill descriptions. Trait cards show eligibility and short descriptions based on the existing trait scope and core pp. 58–60. The exact combat modifiers and procedures still belong to the rulebook. The optional level 3 cap, training eligibility, benefit prices, and one-exchange-per-skill restriction retain their Milestone 1 behavior.

## Save compatibility

New exports use schema version 2 with the same Barbarian rules data version. Milestone 1 (version 1) files are validated by replaying their original journal with recorded dice and the original action boundaries. A version 1 pending choice reopens the scene at the current decision. Already resolved events remain resolved. Imported saves still open as independent copies. The active browser save keys are unchanged, and a version 1 server save upgrades on its first new action. Schema version 2 saves require Milestone 1.1 or later.

Renames and optional notes on individual relationships and languages are saved actions. A reward with several allies or language slots can be named one at a time. These labels leave campaign details and rewards unchanged. The JSON download filename uses the current name after removing invalid characters. Filename generation does not modify the exported data.

## Scope

Additional careers, a full trait catalog, point allocation, career switching, random training, rank, non-human characters, spell selection, and Foundry export remain future work. The inherited license, rules provenance, and rules-content review requirements remain in [RULE_DECISIONS.md](RULE_DECISIONS.md).

## Verification

- `.venv/bin/python -m pytest -q` passed 1,116 cases. The two inherited Starlette deprecation warnings remain.
- `.venv/bin/python tests/smoke_all_careers.py` passed 514 Traveller paths with zero failures.
- `PYTHONPATH=. CHROMIUM_PATH=/usr/bin/chromium .venv/bin/python tests/soc2_browser_smoke.py` passed at 1280×900 and 390×844 with Playwright available. It covered card selection, preserving a training selection, reload during an event, explicit checks, aging without stale dice, retirement, traits, renaming, naming an ally and a language, Unicode and fallback filenames, and file import.
- The supplied five-term Milestone 1 export imported through the API and retained its original log and revision on re-export and reimport.
