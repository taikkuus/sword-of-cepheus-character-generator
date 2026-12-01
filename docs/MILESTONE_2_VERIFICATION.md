# Milestone 2 · Final mechanical verification

**Recommendation: READY TO MERGE WITH DOCUMENTED LIMITATIONS.** One confirmed rules defect was corrected. The independent table checks, deterministic journal tests, both browser viewports, and offline Docker smoke passed. The documented referee decisions below remain within the accepted Milestone 2 scope.

## Sources and audit method

Both private attachments were accessible on disk and readable by Poppler: the 377-page *Sword of Cepheus 2nd Edition* core and the 28-page *Condensed Character Generation v1.1*. I reviewed the prior handoff, implementation report, and rules decision log. I used the core for entry, training, events, benefits, and packages. The condensed guide was used for the already documented martial classification on p. 6 and for identifying variants. The Noble Specialist substitutions, alternate rank bands, and the omitted Sorcerer Religion penalty in the condensed guide remain outside standard play.

The printed tables below were checked against the actual source, including training and benefit row order, repeated entries, material results, and all twelve equipment packages. The new tests use independent expected values for these tables. The career and shared-event sweep separately executes the event data and branches. Source checks cover reported event titles, branch conditions and consequences, skill-only event DMs, check targets, natural extremes, injury Effects, and the adjudication points listed below. The sweep checks both outcomes of ordinary checks and runs each player choice. It uses representative die faces for most numeric results.

## Career coverage

Each row includes a check of the three training tables, all 11 event rows, all six gold and material rows, and the equipment package on core p. 57. Every entry gate and the martial injury modifier were checked.

| Career | Core page | Entry | Conditional coverage and notable checks |
|---|---:|---|---|
| Barbarian | 37 | Open | Hero benefit on both branches, layered Life Event choices and injuries, material roll 3 correction |
| Commoner | 38 | Open | Criminals checks, Stolen Goods acceptance/refusal and level-1 floor, Conscripted injury and Lucky bonus |
| Noble | 39 | SOC 10+ | Duel refusal and acceptance with both check outcomes, injury and SOC loss, reward and Holding income, 150 GP Steed |
| Pirate | 40 | Open | Informant and Slavery choices, maritime checks, explicit Sorcery gain, benefit modifier and repeat Ship reroll |
| Priest | 41 | Open | Dark Arts grants and injuries, Holy War skill gain after either outcome, Secret Knowledge, religious and item rewards |
| Rogue | 42 | Open | Govern 8+ and Liaison 10+ defense, barrister entitlement, wager accounting at stakes 0–5, jail and guild choices |
| Sailor | 43 | Open | Weather, Outpost, all three Thief outcomes, Jack o’ Trades, and Ship |
| Scholar | 44 | EDU 8+ | Worse-of-two injury Effects, separate benefit-roll modifiers, Criminal choices, explicit Sorcery grant |
| Shaman | 45 | END 8+ | Spirit Animal success and loss, alternative Spirit Guide rewards, cumulative spell rewards and pending replay |
| Soldier | 46 | Open | War and Impressed success/failure, duplicated Leadership row retained and martial injury |
| Sorcerer | 47 | INT 8+ | Daemon target differences, Adventure benefit, failed Religion forfeiture, all Spell slots, familiar conversion, Relic table |
| Vagabond | 48 | Open | Traveller check alternatives, language or ally, Work choices, injury and Magic Item reward |

## Confirmed defect and compatibility

| Mechanic | Source | Before | Corrected outcome | Regression |
|---|---|---|---|---|
| Barbarian material roll 3 | Core p. 37 | The legacy label `Endurance` reached the generic material resolver in `human-2`, creating an item and leaving END unchanged. | Row 3 applies +1 END in `human-3`. Stamina rises by 1 and Lifeblood by 2. The benefit costs one roll. | `test_printed_career_tables_and_package` and `test_barbarian_endurance_benefit_and_original_replays` |

The independent table fixture reproduced the defect before the correction. Schema version remains 2. New characters use `human-3`. Existing `human-2` saves, including characters still in progress, use their original table and results. An existing Endurance entitlement is preserved in the journal and inventory. `barbarian-1` still uses the original mechanic, which already raised END. Version 1 migration and version 2 import/replay remain supported. The supplied five-term Barbarian save imported, exported, and reimported with its original age, characteristics, and log.

## Shared mechanics and new regressions

- **Events and checks.** All 44 shared rows run under the human rules. The new journal test follows Hinterlands → City → Unusual and resumes between both injuries and their pending choices. Existing and new tests exercise characteristic versus skill DMs, targets 8 and 10, Effect-based injury, and successive aging rolls from terms four through seven. The Noble Duel regression asserts the resulting injury, characteristic changes, and chosen skill rather than only scene completion.
- **Magic.** Every one of the 36 familiar dice pairs and every one of the 36 potion dice pairs is checked against the printed categories and results. Tests cover two repeated Familiar conversions, every Spell material row, spell rewards from Shaman events and benefits in one journal, duplicate and excessive spell rejection, final Sorcery after skill reductions, and independent Codex ownership. The Sorcerer Religion failure penalty and Pirate, Priest, Scholar, and shared event magic grants are covered.
- **Training, aging, and finalization.** The modern journal runs seven terms with the optional cap enabled and disabled. Tests cover the initial cap and Service overlap, Education unlocking, one characteristic increase per term, Jack o’ Trades, cap overflow, mandatory skill reductions, partial trait and spell selection, and derived values. A second real journal advances five terms to multiple zero characteristics and proves both recovery and death survive reload, export, import, and retries. Dead characters retain their history and cannot claim benefits or finalize.
- **Retirement and integrity.** The tests assert the benefit formula, gains and losses, repeat allowances, once-per-skill exchanges and package purchases, pre-roll exchange order, benefit-order rejection while a balance remains, and unclaimed benefits after death. A malformed, stale, or reused command ID leaves the saved snapshot and journal intact. The complete journal is compared after export and reimport, with fresh rolls disabled during replay. Setup navigation preserves the original dice and removes the abandoned background award. Chromium verifies names, Unicode and fallback filenames, named assets, and reimport.

## Remaining interpretations and limits

| Class | Issue and disposition |
|---|---|
| **Blocking** | None identified after the Barbarian correction. |
| **Non-blocking mechanical limitation** | Sorcerer Relic p. 47 calls for a random magic item without giving a tier. The p. 54 single-use benefit guidance and pp. 285–287 potion pool remain the documented interpretation. No core text found requires another pool. |
| **Non-blocking mechanical limitation** | Rogue barrister p. 42 specifies neither fee nor outcome. The journal records an editable referee entitlement. Shaman p. 45 specifies a related spirit-animal spell without a mapping, so the player and referee select it. |
| **Non-blocking mechanical limitation** | First-term cap overflow remains a project interpretation of pp. 29 and 33. One aging crisis roll covers all zero characteristics because p. 70 does not specify simultaneous handling. The SOC allowance uses contacts pending the p. 25/p. 52 wording conflict. |
| **Non-blocking mechanical limitation** | The checklist and table on pp. 30–31 govern the initial benefit; the p. 73 worked example undercounts it. The zero-term trait inconsistency has no effect on supported characters, which start with at least one term. The seven-term limit remains the scope used for validation. |
| **Deferred feature** | The full trait catalog, optional career changes including the referee-authorized City exception, rank, purchasing, post-creation magic, and familiar combat statistics. No adjudication tests claim that a referee-dependent ruling has been automated. |
| **UI/UX** | General manual playtest feedback is reserved for Milestone 2.1. This verification changed only the version-aware benefit preview needed to display the corrected and historical results accurately. |

The tests cover all rows and the defined categorical branches. They do not exhaust every combination of skill score, characteristic, event order, and dice face across seven terms. Browser automation covered Barbarian and Sorcerer on both viewport sizes. The user's separate Noble/Sorcerer manual acceptance was not repeated. The workspace contained one supplied Barbarian save rather than the individually named exports.

## Commands and results

| Command or check | Result |
|---|---|
| `.venv/bin/python -m pytest -q` | Baseline 1,374 passed. Final 1,462 passed, with two inherited Starlette deprecation warnings. |
| `.venv/bin/python -m pytest -q tests/test_soc2.py tests/test_soc2_human.py tests/test_soc2_final_verification.py` | 436 fantasy cases passed, including 88 new cases and the existing 248-case career and shared-event sweep. |
| `.venv/bin/python tests/smoke_all_careers.py` | 514 Traveller paths passed, zero failed. |
| `PYTHONPATH=/tmp/cepheus-m0-browser:. CHROMIUM_PATH=/usr/bin/chromium .venv/bin/python tests/soc2_browser_smoke.py` | Passed at 1280×900 and 390×844. |
| `docker compose config --quiet` | Passed. |
| `docker build -t cepheus-m2-final:local .` | The direct Cloud build failed at pip certificate validation. A temporary Dockerfile passed the Cloud CA bundle as a BuildKit secret, keeping TLS verification enabled. That build passed. |
| `docker run --rm --network none cepheus-m2-final:local` | Both `/` and `/soc2` and the fantasy JavaScript returned HTTP 200. A `human-3` character could be created and resumed. The notices were present, and neither the private reference directories nor any PDFs were present in the image. |

## Licensing

The tracked OGL text and Section 15 entries match core pp. 361–364 with whitespace normalized. The MIT software license and inherited demo sheet are unchanged. No private PDFs, extracts, or playtest saves entered the Git diff or image. The rules-content notice maintains the OGL and Product Identity boundary, attribution, and SRD 5.1 CC BY 4.0 reference. Public naming/compatibility and inherited Traveller content still need human review before broader distribution. The condensed guide's separate attribution would need another review if its own modified material were incorporated. These are distribution concerns apart from the mechanical merge assessment.
