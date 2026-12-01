# Milestone 2.1 · Character creation content and interface

Milestone 2.1 builds on the accepted Milestone 2 mechanics and the final Barbarian Endurance correction merged in PR #3. All twelve standard human careers remain available. New work covers trait acquisition, spell selection, and the presentation of the existing lifepath.

## Source coverage

Both private PDFs were readable on disk. The 377-page core rulebook governs standard play. The 28-page condensed guide was used as a supplementary cross-check. Its separate rules variants remain outside the standard profile.

| Core pages | Coverage |
|---|---|
| 37–51 | Career and shared events retain their table rows and existing mechanical effects. The active scene presents the circumstances, decision branches, checks, and resolved consequences. |
| 52–55, 62, 285–287 | Material rewards and familiars have reference text and page citations. All 18 potions in the existing Relic pool have mechanical descriptions. |
| 58–69 | All 40 traits appear with prerequisites, mechanics, and their printed citations. The engine handles creation-time effects and choices. |
| 177–180, 193–231 | All 65 spells in the printed catalog have a category, range, duration, casting notes, effects and critical results where specified. The picker lists 48 Arcane spells and 17 Eldritch spells. |

The trait catalog covers the standard human prerequisites. Characteristic gates use the current scores, and skill gates require level 1. Combat Readiness, Merchant, and Signature Weapon each accept either of their listed skills. Ally and Familiar have recorded acquisition rolls. Spells adds two entries to the known-spell allowance. Profession, Sage, and Trade record the chosen field. Signature Weapon records a particular owned weapon, and repeat selections need separate weapons. A player can explicitly defer the remaining selections as a referee entitlement. The save records whether eligible choices remained.

Starting spells use twice the final Sorcery level plus additional spells earned through events, benefits, or traits. The core defines no starting spell levels or category quotas. Both categories are selectable. A spell granted by the Shaman Spirit Animal event requires a thematic choice agreed with the referee. The application records the entitlement and its notes while leaving the thematic judgment to the table.

## Save compatibility

New characters use rules-data profile `human-4`. Save schema remains version 2. The additive fields track trait details, particular weapon IDs, deferred selections, and the spell draft. The new profile preserves the `human-3` career and event mechanics and enables the full trait catalog and editable spirit-animal spell entitlement.

Existing `barbarian-1`, `human-2`, and `human-3` saves retain their original trait catalog and lifepath outcomes. Version 1 still migrates under the existing rules. The old single-spell journal action still replays. Batch confirmation validates all names and the remaining allowance before adding any spells. A repeat of the same request returns the existing result through the action journal. Browser pending selections survive refresh locally. **Save spell draft** records pending selections in the journal so they survive JSON export/import. Reusing search and category filters leaves pending selections intact.

The concise log renders from saved entries. It groups table faces and outcomes, benefit expenditures, and redundant choice and skill entries. It displays the last valid setup assignment and background. The original rolls, superseded setup choices, component package items, and other effects remain in the save and journal. The supplied private `barbarian-1` export imported and re-exported successfully with its original log and without drawing fresh dice.

## Interface changes and manual acceptance checklist

| Area | What to check locally |
|---|---|
| Setup and career selection | Swap two characteristics, return from the career preview, and choose the final background. The visible log should show one effective background award. Inspect an ineligible career and check the current and required scores. The preview tables show the skills and rewards in printed order without roll numbering. |
| Noble career | Enter with SOC 10. Select Govern in one training table and verify that both appearances highlight while confirmation gives one increase. Inspect Hunting or Duel to see the choices and branches. |
| Event and injury scenes | Confirm that the active scene shows the context and possibilities, then shows applied effects separately. A check preview gives its target, dice, DM and chance. A roll gives the result and Effect. Acknowledging an event clears its dice from the next scene. |
| Retirement | Open Gold, Material, Exchange, and Package. Each has its own confirmation and details. Buy a package and check the disabled package card and grouped log. Make a random roll while another benefit remains and check the disabled Exchange card. A Noble Steed result shows a 150 GP allowance. |
| Traits and spells | Search for a trait by its effect, inspect an unavailable result and its current prerequisite, then pick a trait or explicitly defer. With Sorcery or a spell reward, select spells across the two filters. Save the draft, export, and import it. Verify that it remains pending until batch confirmation. |
| Rewards and sheet | Inspect a potion or familiar and its printed reference. Edit a referee-selected reward in the summary and check the exported notes. The completed sheet separates skills, traits, known spells, gear, allowances, relationships, and other applicable sections. An imported deceased character displays the cause and age of death with unclaimed benefits and its export action. |
| Desktop and phone | Verify that the three desktop panels scroll independently, the center resets for a new stage, and the log follows only when it is already near the bottom. At phone width, the active stage, summary, and history use the page scroll. Tab and use Space to select a trait. |

## Rules decisions and distribution boundaries

- **Prophecy (p. 66).** The text references a spell called *Prophetic Trance*. The spell index has no entry under that title. The weekly vision, no Sorcery roll, and no mishap are shown as written. The referee determines the missing procedure. The distinct spell named *Prophetic Destiny* has its own entry (pp. 224–225).
- **Signature Weapon (p. 68).** The app accepts identifiable weapons obtained in career packages. A benefit that still represents a purchase allowance does not identify a weapon. The player may defer a selection pending referee approval of an individual weapon acquired outside this generator.
- **Relic (p. 47).** The existing project interpretation uses the 18-potion pool (pp. 285–287). Reward presentation adds source references and descriptions while preserving the pool and dice mapping.
- **Existing referee decisions.** The barrister terms, spirit-animal theme, optional City career change, and previously documented caps, relationships, and aging rulings remain as recorded. The interface does not validate post-creation combat, spellcasting, equipment purchases, or referee adjudication.

The descriptions are original mechanical paraphrases and factual references. The project uses the existing neutral labels **Construct Servitor** and **Summon Riding Mounts** for titles containing reserved names. The inherited MIT software notice, the complete OGL 1.0a text and Section 15, and the SRD 5.1 CC BY 4.0 credit remain in place. Public naming, compatibility wording, and the inherited Traveller material still warrant distribution review. No private PDFs, extracted copies, or character saves were added to Git or the image. The inherited `demo_sheet.pdf` is an upstream generated sheet and is excluded from the Docker build. [Rules-content notices](../licenses/RULES-CONTENT.md)

Deferred scope includes non-human careers, additional optional generation rules, rank, equipment shopping, familiar combat or advancement, post-creation spellcasting automation, print/PDF and Foundry formats, and visual rebranding.

## Verification

| Command or check | Result |
|---|---|
| `.venv/bin/python -m pytest -q` | 1,493 passed, including the 1,462-case accepted baseline and 31 new cases. Two inherited Starlette deprecation warnings. |
| `.venv/bin/python -m pytest -q tests/test_soc2.py tests/test_soc2_human.py tests/test_soc2_final_verification.py tests/test_soc2_content.py` | 467 fantasy tests passed. Covers the twelve-career and shared-event sweeps, replay, trait gates and acquisition, spell lists, retry/validation, and reward references. |
| `.venv/bin/python tests/smoke_all_careers.py` | 514 Traveller paths passed, zero failures. |
| `PYTHONPATH=.:/tmp/cepheus-m0-browser CHROMIUM_PATH=/usr/bin/chromium .venv/bin/python -m tests.soc2_browser_smoke` | Barbarian, Noble and Sorcerer passed at 1280×900 and 390×844. Includes filtering, scrolling, keyboard selection, concise log, spell draft import, potion scene, deceased sheet and filenames. |
| `docker compose config -q` | Passed. |
| `docker build --secret id=proxy_ca,src=/etc/ssl/certs/ca-certificates.crt -f /tmp/soc21.Dockerfile -t soc2-milestone-21 .` | Cloud build passed with the host CA mounted for the pip layer and TLS verification enabled. The temporary Dockerfile is the repository Dockerfile with the existing Cloud BuildKit CA workaround applied. |
| `docker run --network none --rm --entrypoint python -i soc2-milestone-21 - < /tmp/soc21-offline.py` | The loopback runtime probe checked HTTP 200 at `/` and `/soc2`, schema 2 with `human-4` creation, license files, and absence of private reference files. |

The source-derived tests use independently listed trait prerequisites and spell categories, selected printed numerical examples, and the existing independent career and reward tables. Metadata coverage tests check that descriptions and citations are present. Automated checks cover defined interactions and representative browser paths. The manual checklist remains the local acceptance step.

## Run locally

From a checkout of the PR branch, the Docker command is the same in PowerShell and Bash.

```powershell
docker compose up --build
```

Open [the character generator](http://localhost:2026/soc2). The inherited Traveller app is at [the root URL](http://localhost:2026/).

The dependencies were tested with Python 3.12. For a Windows checkout with Python 3.12 registered with the Python launcher, run:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Open [the Python dev server](http://127.0.0.1:8000/soc2). In Bash, create the environment with `python3.12 -m venv .venv` and use `.venv/bin/python` for the two remaining commands. Local saves use `data/soc2/saves` by default. Docker persists its save directory in the Compose data volume.

## Saved character management supplement

Open **Manage characters** beside Resume. The list shows the name, career, age, and status of the saves registered in this browser. Search by name, career, or status, and sort by name in either direction. Each available row can be renamed, resumed, or exported. Select several rows with their checkboxes for bulk actions. Selections persist across search filters and the permanent-delete confirmation lists every targeted save.

- **Remove from browser** clears the selected entries from the browser’s list. The server saves remain intact. Removing the active character returns the page to character creation, and other open tabs in that browser clear the removed character.
- **Delete permanently** asks for confirmation before deleting each confirmed server save and clearing its entry, active reference, and local spell draft. Export first to retain a portable backup.
- The server checks the save ID and revision and serializes deletion with character updates. A revised or unreadable save is retained. A bulk request can succeed for some rows while retaining the rows that need review. The manager reports the results.
- The manager looks up only the IDs registered in the current browser. The action journal and save format stay compatible with earlier releases. The Traveller route and storage are outside this feature.

For local acceptance, rename and export a completed character, remove an in-progress character from the browser, then cancel and confirm a permanent deletion on disposable characters. Try bulk selection across search filters. Check that the Resume dropdown reflects the changes after reload.

Supplemental verification passed 1,505 pytest cases, including 479 fantasy cases and 12 new library cases. Both browser sizes passed the management flow, including cross-tab removal, confirmation cancellation, mixed bulk deletion, and reload. All 514 Traveller smoke paths passed. The offline Docker probe verified confirmed deletion (HTTP 204), subsequent resume (HTTP 404), and HTTP 200 for both application routes.
