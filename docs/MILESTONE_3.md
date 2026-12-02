# Milestone 3 · Generation settings and optional rules

Open **Generation settings** in the top navigation at `/soc2`, or open it directly at `/soc2/settings`. The new character screen reviews the saved options and lets the player edit them before beginning. Settings are individual browser preferences. Each new character records its own settings in its save.

## Requirements and verification

| Requirement | Status | Implementation and coverage |
|---|---|---|
| Persistent settings and source labels | Implemented | The centralized page and new-character review use one settings form. Browser tests save and reload the options, start a character, change settings for the next character, and compare the original export before and after. |
| Fixed, random and 42-point characteristics | Implemented | Fixed and rolled arrays can be reordered. The point allocation displays the running total and requires exactly 42 nonnegative whole points. API tests exercise valid and invalid totals and record all six rolled results. The browser tests allocation and rolled characteristics. |
| Choose and Roll training | Implemented | Choose shows alphabetized skill cards. Roll uses the six printed row positions of the selected eligible table. Tests exercise Service and Specialist duplicates, Advanced Education eligibility, capped results and the first-term limit. |
| Initial Service training | Implemented | A new career starts with its full Service list and one level-1 Service choice or roll in term one. The existing background skill stays at level 1. A switch grants one previously unknown Service skill at level 0. Tests cover both initial modes and browser coverage exercises rolling after a switch. |
| Variable terms and aging | Implemented | Fixed four-year, 1d6, and 2d3 terms use actual recorded years. API tests replay all three and verify that aging starts after term four, even when the character is younger than 30. |
| Career switching | Implemented | A switch begins the following term, can return to a previously held career, and uses cumulative training picks. API tests verify that switching is disabled by default, multiple switches, returning to a career and training in term four. |
| Career-specific benefits and penalties | Implemented | Credits, costs and exchanges carry a career ID. Retirement offers the associated cash, material and equipment tables. Tests cover all three penalty settings, the depleted old-pool case, and spending from two careers. |
| Optional rank | Implemented | Finalization rolls 2d6 per served career, based on current SOC and the career’s core rank table. Noble uses its separate table. Tests cover separate modifiers and promotions for two careers, one-career rank and edge SOC values. |
| Five campaign packages and skip | Implemented | After retirement and before final skill validation, the package picker offers one level-1 skill. It disables skills at level 1 or higher. Tests verify all five lists, training a level-zero skill and skipping. |
| Historical journals and Traveller | Verified | The save schema remains version 2. New saves use `human-5`, and existing profiles can be opened or imported without the new settings fields. The browser suite exercises existing lifepaths and the Traveller smoke suite covers `/`. |
| Delivery | Implemented | The branch targets `main`. Screenshots below use generated test characters. The manual checklist and exact verification commands are included here. |

## Source decisions

- The 2024 core rulebook supplies characteristic generation (pp. 24–26), training and variable terms (pp. 29–31), packages (p. 32), switching and the level-3 cap (p. 33), ranks (pp. 34–35), and aging (p. 70). The Condensed Guide contributes the selectable Roll training variant and the 1d6 term setting (pp. 4–5). The core checklist also offers 1d6 terms. The 2d3 setting is a project option.
- Point allocation uses the core table’s zero floor and the 42-point budget. When applying aging to a point-built character, an aging crisis requires an actual drop to zero. An injury or a characteristic penalty leaves a score already at zero at zero.
- A rolled row that would violate the initial Service award or skill cap records the result and leaves the choice or training pick available. After a switch, Choose offers unknown Service skills, and Roll uses the printed rows and retries already-known results. If all Service skills are already known, the next term proceeds with existing skill levels.
- The one initial benefit belongs to the first career. Each term adds one benefit to the career served. The selected penalty removes one from the source chosen by the player. When the old-career option meets an empty old pool, the new term covers the cost and the ledger identifies the fallback. That edge case keeps balances nonnegative and charges one benefit for the switch. Ordinary event costs and bonuses follow the career of the event. An event that explicitly takes all accrued benefits still clears all pools. A return to a career uses that career’s existing pool and final rank. The equipment purchase uses the selected career’s package and counts toward the existing limit of one purchase per character.
- SOC outside the listed rank range maps to its nearest row. Modifiers and promotions stop at the table’s lowest and highest titles. Each promotion counts two skill exchanges against the same career’s pool.
- Campaign packages use the existing skill name **Melee** for the printed **Melee Combat**. Package and skill acquisition precede the existing final INT + EDU validation. The group can coordinate party-wide exclusivity outside the generator.
- Random backgrounds, extra referee-assigned zero-level skills, revised condensed career tables and events, condensed rank, extra characteristic purchases, custom packages, and party-wide tracking are deferred as specified. The existing human career data and events remain the core definitions.

## Screenshots

| View | Captures |
|---|---|
| Settings | [Desktop](screenshots/milestone-3/settings-desktop.png) · [Mobile](screenshots/milestone-3/settings-mobile.png) |
| New character and training | [Point allocation](screenshots/milestone-3/point-allocation.png) · [Rolled training](screenshots/milestone-3/rolled-training.png) |
| Retirement and finalization | [Benefits by career](screenshots/milestone-3/retirement-by-career.png) · [Campaign skill](screenshots/milestone-3/campaign-package.png) · [Career ranks](screenshots/milestone-3/career-ranks.png) |

## Local acceptance

Run `docker compose up --build` and open `http://localhost:2026/soc2`. To verify the new settings in one lifepath, enable Roll training, a variable term length, switching, ranks, and campaign packages. Begin with the settings review, complete two terms in different careers, and use each career’s available benefits. Choose a package skill and finish to see each rank. Change the browser settings and resume the finished character to check that its settings and history stay attached to the original save.

## Boundaries

Generation preferences are per browser profile. The character JSON carries its own options and is portable across browsers. Desktop and mobile browser verification used Chromium viewport emulation. Private PDFs and private saves remain outside the branch and image.

## Verification results

| Command or check | Result |
|---|---|
| `.venv/bin/python -m pytest -q` | 1,510 baseline cases passed. 1,532 passed after the milestone, with two inherited Starlette deprecation warnings. |
| `.venv/bin/python -m pytest -q tests/test_soc2*.py` | 506 fantasy cases passed, including 22 new settings cases, the human career and shared-event sweeps, save replay, and migration. |
| `.venv/bin/python tests/smoke_all_careers.py` | 514 Traveller paths passed, zero failures. |
| `SOC2_SCREENSHOTS=docs/screenshots/milestone-3 PYTHONPATH=.:/tmp/cepheus-m0-browser CHROMIUM_PATH=/usr/bin/chromium .venv/bin/python -u -m tests.soc2_browser_smoke` | 1280×900 and 390×844 passed. Coverage includes the existing lifepaths, the settings page, browser persistence, random training and terms, multicareer retirement, a campaign package, rank, and JSON. |
| `docker compose config -q` | Passed. |
| `docker build --secret id=proxy_ca,src=/etc/ssl/certs/ca-certificates.crt -f /tmp/soc21.Dockerfile -t soc2-milestone3-test .` | Passed using the temporary Cloud CA workaround with TLS verification enabled. |
| `docker run --network none --rm --entrypoint python -i soc2-milestone3-test - < /tmp/soc3-docker-smoke.py` | Passed. All three routes returned HTTP 200 and an optional-settings character used schema 2 and `human-5`. The image excluded private material and retained the license notices. |
| Supplied historical save | The `barbarian-1` JSON round-trip kept its original journal and historical log. |
