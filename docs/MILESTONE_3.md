# Milestone 3 · Generation settings and optional rules

Open **Generation settings** from `/soc2` or go directly to `/soc2/settings`. The new-character screen reviews the browser preferences before starting a lifepath. Each character keeps a separate settings snapshot in its JSON save.

## Final acceptance requirements

| Request | Implementation and verification |
|---|---|
| 1 · Approved corrections | Core p. 32 lists Battle in the Military package. All five lists were checked independently. New point allocations use six whole scores of 2–12 totaling exactly 42. Equipment packages cost one benefit from their own career and can be purchased once per distinct career. Core p. 29 is cited for optional 1d6 terms. |
| 2 · Generation settings | The centered, responsive form uses checkboxes for toggles, keeps the switch penalty preference while disabled, and preserves the name entered before opening the settings dialog. Browser tests check selected-value width, control alignment and browser persistence. |
| 3 · Point allocation | Six characteristic cards show scores, DMs, live totals, Stamina, Lifeblood, skill capacity and the four restricted careers. Tests exercise both score bounds, exact totals, reset and responsive widths. |
| 4 · Random training | Ordered d6 rows display current and resulting levels and reroll reasons. A capped result keeps the pick. The initial Service and switch awards show their own tables and results. Soldier's repeated Leadership rows remain independently rollable. |
| 5 · Term completion and switching | Continue previews the next term. Switch opens the shared career grid and previews requirements, the Service award, benefit funding and carried progress. Cancel leaves the journal revision and dice unchanged. Retire previews benefits and traits. |
| 6 · Career summaries | The side panel shows each career, active service, completed and in-progress terms, and benefits. The completed sheet consolidates repeated careers and keeps a chronological timeline. Rank details show the recorded dice, base rank, modifier, promotions, final rank and bounds. |
| 7 · Multi-career retirement | Direct career buttons update the funded benefit options, clear an open spending preview, and disable exhausted pools. The benefit confirmation identifies the paying career. The first random benefit roll closes skill exchanges and each skill can be exchanged for at most once across careers. |
| 8 · Campaign packages | Skill cards show untrained or level 0 progressing to level 1. A player can change or skip a package before claiming a skill. The app explains how players and the referee coordinate party-wide availability. |
| 9 · Batch traits | Accessible checkboxes support partial confirmation, multiselection across filters, browser and JSON drafts, and deferral. The journal preserves submitted order and any pending reward scenes. Eligibility is checked again after each reward, and a rejected pick leaves its entitlement available. |
| 10 · Skill descriptions | All 27 skills have original summaries and printed page citations. Cards use the concise text and the existing mechanical detail popover shows the expanded reference. |
| 11 · Visible lifepath | The log and term summaries pair training rolls with outcomes, identify term lengths and career-specific spending, and show campaign skill transitions and final ranks. The raw log, roll history and action receipts are preserved. |
| 12 · Save compatibility | Schema 2 remains current. New saves use `human-6`. Earlier settings and outcomes replay under their saved rules profiles. The browser labels settings that are inferred legacy defaults. |
| 13 · Mechanical regressions | Deterministic cases cover point allocations, capped and duplicate training results, service rerolls, switches and costs, distinct equipment packages, shared skill exchanges, rank bounds, campaign validation, and portable trait drafts and pending rewards. |
| 14 · Browser acceptance | Chromium coverage exercises the modified settings, training, switching, retirement, traits, skill details and final character sheet at desktop and mobile viewport sizes. |
| 15 · Delivery | The changes target PR #5. Verification results, screenshots and a local retest checklist appear below. |

## Sources and rulings

- Core pp. 24–26 supplies the fixed array, 2d6 generation and the optional 42-point budget. The approved 2–12 bounds apply only to the starting point allocation in `human-6`. Later gains, injuries, aging and rewards use their own rules. When an older point-built character begins with a characteristic at zero, an aging crisis still requires an actual drop to zero.
- Core pp. 29–31 supplies the training and term procedure, including optional 1d6 terms on p. 29. The Condensed Guide supplies Roll training as an opt-in. Dice use the core career rows as printed, including duplicates. The 2d3 term length is a project option. Aging starts after four completed terms under all three term lengths (core p. 70).
- Core p. 32 supplies the five campaign skill packages. The Military list includes Battle, Leadership, Artillery, Melee Combat and Archery. The generator calls Melee Combat **Melee**. The package award precedes final INT + EDU validation and trait selection.
- Core p. 33 supplies career switching. The ledger assigns the one initial benefit to the first career and each term's benefit to the career served. If a switch is configured to deduct from the old career and its balance is empty, the new term covers the cost. Ordinary event costs and bonuses follow the career that generated them. An explicit loss of all accrued benefits clears all career pools.
- The project ruling for equipment packages extends core pp. 31 and 52 and the printed career tables on pp. 37–48. Each distinct career may fund one purchase from its own pool. Returning to it uses the same purchase history. Gear and coins accumulate normally. Skill exchanges and random benefit rolls keep their existing order.
- Core pp. 33–35 supplies rank. Roll separately for each career served, even after its benefit pool is exhausted. A career gains one promotion for every two skills bought from its own benefits. Noble uses its separate SOC table. Base SOC maps to the nearest printed row when outside its range. The adjusted result stops at the first or last rank title.
- Core pp. 17–23 supplies the skill catalog. The expanded references also cite the relevant sections for derived health, healing, morale, thrown weapons and starting spells. The rules displays use mechanical paraphrases under the existing [rules-content notice](../licenses/RULES-CONTENT.md).

## Save compatibility

- A character keeps the rules profile assigned at creation. An in-progress `human-5` save continues to allow its original unrestricted point allocation, original Military menu and one equipment package per character. It receives the refreshed UI and can use trait batches and package navigation. A new `human-6` character uses the approved corrections.
- For earlier profiles, the save retains the recorded characteristic generation method and level-3 cap. Settings introduced in Milestone 3 use legacy defaults, identified explicitly in the settings review. Changing browser preferences affects future lifepaths.
- Schema 2 accepts the additive fields for purchased careers and trait drafts, queues and notices. Existing documents can omit these fields. Pending trait drafts travel with browser JSON exports. A confirmed batch is journaled in the order selected, and a reward scene can be resumed after import without rerolling an already resolved result. The repeated Signature Weapon trait requires distinct owned weapons. The player may select another weapon in a later batch if an entitlement remains.

## Screenshots

These captures use generated browser-test characters.

| View | Captures |
|---|---|
| Generation settings | [Desktop](screenshots/milestone-3/settings-desktop.png) · [Mobile](screenshots/milestone-3/settings-mobile.png) |
| Allocation and training | [Desktop allocation](screenshots/milestone-3/point-allocation.png) · [Mobile allocation](screenshots/milestone-3/point-allocation-mobile.png) · [Random training](screenshots/milestone-3/rolled-training.png) |
| Career switching and retirement | [Career selection](screenshots/milestone-3/career-switch-preview.png) · [Switch confirmation](screenshots/milestone-3/career-switch-confirmation.png) · [Retirement pools](screenshots/milestone-3/retirement-by-career.png) |
| Finalization | [Campaign package](screenshots/milestone-3/campaign-package.png) · [Batch traits](screenshots/milestone-3/batch-traits.png) · [Completed sheet and rank details](screenshots/milestone-3/career-ranks.png) |

## Local retest checklist

1. Run `docker compose up --build` and open `http://localhost:2026/soc2`. Check that the Traveller generator still opens at `http://localhost:2026/`.
2. Open Generation Settings. Enable 42-point allocation, Roll training, switching, rank and campaign packages. Try disabling switching and reenabling it to verify that the penalty preference survives. Choose 1d6 or 2d3 terms.
3. Start a new character. Try the plus and minus controls and reset. Check the live skill capacity and Noble, Scholar, Shaman and Sorcerer eligibility. Confirm 42 points and compare the Service and Specialist tables as you train.
4. Complete a term, preview a switch and cancel. Then switch, complete a second term and retire. Change between career pools with a benefit preview open. Purchase both equipment packages and verify the correct balances and gear.
5. Preview Military and check that Battle is available when untrained. Change packages before claiming a skill. At three or more terms, select two traits across different search queries. Refresh and export to check the draft, then confirm and resolve any pending rewards.
6. Inspect career years and rank details on the completed sheet. Change global settings and resume an older character to compare its recorded settings and history.

## Verification results

| Command or check | Result |
|---|---|
| `.venv/bin/python -m pytest -q` | 1,532 baseline tests passed. 1,541 passed after the refinements, with two inherited Starlette deprecation warnings. |
| `.venv/bin/python -m pytest -q tests/test_soc2*.py` | 515 fantasy tests passed, including the twelve human career and shared-event sweeps, replay and migration. |
| `.venv/bin/python tests/smoke_all_careers.py` | 514 Traveller paths passed, with zero failures. |
| `SOC2_SCREENSHOTS=docs/screenshots/milestone-3 PYTHONPATH=.:/tmp/cepheus-m0-browser CHROMIUM_PATH=/usr/bin/chromium .venv/bin/python -u -m tests.soc2_browser_smoke` | The existing and targeted flows passed at 1280×900 and 390×844. Six-card allocation was also checked at 1740 pixels. A local Chromium executable and Python Playwright are required for this script. |
| `docker compose config -q` | Passed. |
| `docker build --secret id=proxy_ca,src=/etc/ssl/certs/ca-certificates.crt -f /tmp/soc21.Dockerfile -t soc2-milestone3-acceptance .` | Passed. The ordinary build encountered a Cloud proxy certificate error. The session-only Dockerfile mounted the CA during pip installation with TLS verification enabled. |
| `docker run --network none --rm --entrypoint python -i soc2-milestone3-acceptance - < /tmp/soc3a-docker-smoke.py` | Passed. `/`, `/soc2` and `/soc2/settings` returned HTTP 200. Character creation used schema 2 and `human-6`. Confirmed deletion worked. The image included the license notices and excluded PDFs and saves. |
| Supplied historical JSON | The `barbarian-1` export replayed all 35 journal entries with its original log and settings. The supplied save and private references stayed out of Git. |

## Boundaries

Mobile testing used Chromium viewport emulation. Party-wide package exclusivity is coordinated by the players and referee. Earlier rules profiles intentionally retain their own starting bounds and benefit accounting. Optional point allocation, training, term length, switching, rank and packages remain opt-ins. The project continues to defer random backgrounds, additional referee-assigned level-zero skills, condensed career tables, custom packages and non-human characters.
