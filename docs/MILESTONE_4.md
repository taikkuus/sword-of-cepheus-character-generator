# Milestone 4 · Non-human character generation

## Rules coverage and source audit

The 2024 core and Condensed v1.1 PDFs were opened as files. Printed core pages match PDF page numbers in the relevant ranges. Condensed v1.1 covers humans and does not supply alternative non-human rules. The table lists the twelve options on core pp. 74–99. Lizardfolk appear in the bestiary, without a player species entry here.

| Species | Starting adjustments | Abilities and qualifications | Career training, event rows, and retirement |
|---|---|---|---|
| Antediluvian | INT +2, END −2 | Aging +4, reaction +2 with supernatural Chaotic beings, +4 against illusion or charm. The printed CON is interpreted as END. Core p. 76. | Dedicated career. Service, Specialist, Advanced Education, eleven events, gold and materials on p. 77. High Sorcery and Research can trigger a Mishap. |
| Draconid | STR +2, DEX −2 | Fire resistance with Advantage, daily flame, limited flight. Core p. 78. | Dedicated career, all tables on p. 79. Dragon Hunt can take the worse of two injury checks. Sorcery on Advanced Education. |
| Dwarf | END +2, DEX −2 | Advantage against poison, disease, fear and magic, low-light vision, construction lore. Cannot learn Sorcery. Alchemy and Artifice remain available. Core p. 80. | Dedicated career, all tables on p. 81. Mercenary Work can take the worse of two injury checks. |
| Elf | DEX +2, STR −2 | Aging +2, natural stealth and surprise, magical defenses and keen eyes. Core p. 82. | Dedicated career, all tables on p. 83. Sorcery training, a spell event, spell and familiar material benefits. |
| Geckofolk | DEX +2, EDU −2 | Low-light vision, effortless climbing, tail shedding to recover from a Mortal Wound. Core p. 84. | Dedicated career, all tables on p. 85. Tails, You Lose narrates tail loss and Life Insurance grants one future Rebirth favor. |
| Gnome | INT +2, STR −2 | Aging +2, natural stealth and surprise, defensive size, three starting spells, small weapons. Core p. 86. | Dedicated career, all tables on p. 87. Sorcery Service, Mishap on High Sorcery, familiar and spell materials, magic item with possible quirk. |
| Goblin | DEX +2, SOC −2 | Urban and underground stealth and surprise, escape modifier and small weapons. Core p. 88. | Dedicated career, all tables on p. 89. Sewage and Scavenging reduce END on failed checks. Shaman can grant Sorcery. |
| Halfling | DEX +2, END −2 | Stealth and surprise, reaction and intimidation adjustments, pickpocketing and small weapons. Core p. 90. | Dedicated career, all tables on p. 91. Arrested branches into self-defense or barrister, plus different checks and relationship outcomes. |
| Centaur | STR and END each +1d6, DEX −2 | Large size, movement and terrain limits, strength threshold for one-handed use of two-handed melee weapons. Core p. 92. | Dedicated career, all tables on p. 93. Injury rolls may take the higher Effect. Academic rolls on Advanced Education independently of EDU. Travel and Merchant offer languages. Barding is a material benefit. |
| Insectoid | DEX +2, SOC −2 | Common disease immunity, resistance to poison and unusual disease, limited flight, small weapons, natural armor 3. Core p. 94. | Dedicated career, all tables on p. 95. Trade Caravan, Robbery, Nest Mother and shared Life Event outcomes. |
| Revenant | END +2, SOC −2 after retirement spending | Undead resistances, vulnerabilities, feeding and recovery, mission, and advancement restrictions after mustering out. Core pp. 96–97. | Start with a human career and use its tables and equipment (pp. 37–48, 56–57). Human career rank can use its printed table (pp. 34–35). |
| Troll | STR and END +2, INT and EDU −2 | Large equipment and mounts, social penalty and rapid recovery. Core p. 98. | Dedicated career, all tables on p. 99. Shaman may grant Sorcery. |

Core p. 74 replaces the human background skill with species and reduces the trait allowance by one. It also lets the referee permit ordinary human careers with their own events. The species pages specify no alternate starting age, characteristic generation method, term interval, general injury modifier, or extra trait restrictions beyond named abilities. Apply the common generation procedures (pp. 24–33) and aging onset and injury procedure (pp. 70–71), then apply each expressly listed exception. Species language plus additional languages from positive EDU DM follows pp. 22, 25 and 52. The core has no dedicated printed non-human rank titles (pp. 34–35) or named equipment bundles (p. 56). Dedicated-career packages use a referee selection capped at gold result 3. The existing one-package-per-career rule still applies.

## Architecture and save compatibility

- Species definitions live in the fantasy rules catalog. Dedicated careers use the same typed career and event models as human careers. Shared training, injury, term, benefit and finalization actions use the existing server validation and injected dice.
- New browser characters use the species-capable rules profile `species-1`, including the default Human choice. API clients omitting the species keep the former `human-6` defaults. Existing saves replay under their recorded rules profiles. Schema 2 gains defaulted species and special-effect fields, plus an original species for replay. The journal retains species changes and rolls so restoration cannot grant the same adjustment twice.
- Generation applies the selected method to base scores. A species adds its adjustments after assignment. The project 2–12 allocation bounds and 42-point budget apply to the base values. Effective scores may reach zero or exceed 12 (core p. 26 includes both score bands). Aging crises only trigger on a fresh reduction to zero. Revenant transformation uses a zero floor if the late SOC loss would take it below zero.
- The Centaur description calls for +1d6 to STR and END (p. 92). This implementation uses two independent rolls before assignment and retains the base array and bonus dice when reconsidering species before career entry, including after returning from characteristic confirmation.
- All species begin at 14 and start aging checks after term four. The age on the sheet uses the actual term lengths. Aging uses the completed-term penalty and the printed species bonus regardless of years spent under variable terms (pp. 29, 70, 76, 82, 86).
- The Revenant starts a human career without the referee toggle, keeps the species-wide background and trait rules on p. 74 and transforms once after benefit spending. Human career eligibility uses its pre-transformation characteristics. Its language follows its human origin. Skill capacity, additional languages and optional rank use final scores.
- Dedicated careers have no martial rating in their source entries and use the ordinary injury DM. Human careers retain the existing classifications. For Centaur injury rows, “higher result” means the higher numerical injury Effect. Draconid and Dwarf career events that explicitly take the worse result use the lower Effect. Centaur Academic uses the printed Advanced Education column even below EDU 8.
- Halfling Sneak checks use Advantage. Insectoid immunity prevents the shared ordinary City Plague. For Dwarves, the plague’s self-treatment check is treated as their disease resistance check. For Draconids, the City Fire DEX check is treated as resisting harm from fire. These interpretations are scoped to the clearly identified events (pp. 15, 51, 78, 80, 90, 94). Unspecified terrain, targets and other situational abilities are described for referee use. Trolls apply the printed −2 social penalty to Carousing, Deception, Govern, Leadership, Liaison, Steward and Streetwise (p. 98, with examples of social skills in the core Reaction rules).
- The Dwarven Sorcery restriction applies to Service, training, skill grants and exchanges. An unavailable roll preserves the training pick. The Fey, Shaman, and Centaur Magic preserve their printed rewards. Innate Gnome spells are separate from Sorcery and event spell entitlements. No dedicated-career spell codex is automatically granted.
- Dedicated-career gear is a named referee allowance at the printed gold result 3 total (p. 56), including any unspent balance. The player can record agreed equipment and any remaining gold in its note. The app preserves the printed human packages for human careers. Dedicated careers identify rank as referee-determined. Printed human rank titles apply only to human careers actually served, and each career keeps its own pool, package and rank promotion accounting.

## Requirements and verification

| Requirement | Evidence |
|---|---|
| Source coverage | Core and condensed files were read. The coverage matrix above identifies characteristic and lifepath exceptions by page. |
| Species and setup | Desktop and mobile exercise selecting the card body, opening details independently, refreshing, changing species before assignment, and showing the Centaur rolls and effective values. API fixtures complete all twelve lifepaths. |
| Career rules | Independent expectations cover eleven sets of printed training, events and retirement tables, all 121 event rows, printed check alternatives and targets, and all 132 gold and materials positions. Branch sweeps execute choices and successful and failed checks, with shared Life Events exercised in three locations. |
| Optional settings | Fixed, rolled and point starts, both training modes, all three switch costs, separate pools, packages, rank availability and variable terms are exercised. Human-career permission remains a snapshot from creation. |
| Special mechanics | Independent API cases exercise the better injury result and off-threshold Academic roll, species hazard responses, Gnome spell selection, Dwarven training restrictions, the Revenant transition, and staged Antediluvian Mishaps. |
| Aging and finalization | Deterministic Halfling cases cover shorter terms, a crisis at term four, recovery and death. Test exports cover benefits, final skill capacity, languages, innate spells, zero initial trait allowance and prior human rules. |
| Persistence | API tests retry commands, resume and import during species choices, events, retirement, spell drafts and the completed sheet. Falsified species and origin data fail replay. Browser smoke exercises live resume, management and round-trip export. |
| Licensing and privacy | Species abilities and event situations are new mechanical summaries. The MIT and rules-content notices and repository and Docker exclusions remain in force. |

## Known limitations and referee decisions

- Dedicated careers do not have printed gear lists, fixed leftover cash or rank tables. Gear selections and unspent cash are recorded in referee notes. Fitted barding has no printed material or price for a Centaur (pp. 93, 147–148).
- Mishaps, mutations and corruption use the core d66 tables (pp. 181–192). Permanent reductions, aging years, forgotten spells, corruption thresholds and immediately rolled values are recorded. Combat, creature encounters, temporary spell effects, restoration and the consequences of sudden aging remain referee decisions. The journal carries the result and applicable duration or damage into play.
- The Troll entry’s acid and fire healing wording does not specify which rate is “normal” (p. 98). The ability shows the printed relationship and asks the referee to determine timing. Flight rest calculations use the book’s worked examples (pp. 78, 94).
- The source reserves proper names, settings, artwork and detailed examples (printed legal notices and OGL pp. 361–364). The generator uses the generic species and career labels needed for the mechanics, with no publisher art or setting-specific proper names. Confirm those labels and compatibility wording before any wider distribution.

## Final acceptance refinements

| Requirement | Delivered and verified |
|---|---|
| 1. Species before assignment | Character setup leads to a separate species grid, with Human selected by default and explicit confirmation. During assignment, **Change Species** opens a separate view. Details leave the current selection intact. |
| 2–3. Base scores and adjustment dice | Swaps and point allocations persist during setup navigation and refresh. Returning to Centaur reuses its two recorded dice. Reset restores the base arrangement. Confirmed base scores travel with the journal on export and import. |
| 4. Setup history | The visible log shows the final species, base scores and signed adjustments. The journal retains the full setup history. |
| 5–6. Career selection | The sole dedicated career opens its preview and requires **Confirm career**. With human careers enabled, the dedicated career appears first and human prerequisites apply. Printed training order is preserved, including Academic row 4 granting Govern below EDU 8. |
| 7. Equipment allowance | The preview, retirement controls, receipt and sheet identify the allowance and its referee-approved use. One benefit buys one allowance per distinct career. Its balance is separate from spendable gold. Human packages retain their existing accounting. |
| 8. Visible outcomes | Permanent injuries combine the recorded die and injury. Characteristic injuries retain before and after scores. Event-granted, species and EDU language entitlements have separate labels. The Revenant's transformation values appear together, with a separate mission entitlement. |
| 9–10. Dwarf Sorcery and spell rewards | Targeted coverage includes initial and new-career Service, choose and roll training, career events, retirement exchanges and trait prerequisites. Campaign packages have no Sorcery entries. An untrained generation check uses DM +0. Known-spell entitlements stay selectable and carry a referee notice. |
| 11. Revenant transformation | The browser flow records the injury from END 6 to 5, then checks that the final benefit triggers END 7 and SOC 3. Athletics 2 gives Stamina 9 and Lifeblood 18. The mission stays editable. General non-human background and trait rules apply throughout. |
| 12–13. Save compatibility | Desktop and mobile complete, export, import and refresh Centaur, Dwarf and Revenant characters. Pre-refinement species-1 saves and the historical Human Barbarian preserve their state and journal on re-export. |
| 14. Layout and details | The desktop panels use approximately 20% / 60% / 20%, with independently scrolling panels. Species and training cards have compact previews and separate Details controls. Species abilities have bold labels. Chromium checks the responsive layout and popover bounds. |

The existing validated species-change action is also available after explicitly returning to assignment before career entry. The original base array and any species dice remain in the journal. Saves retain schema 2 and their recorded rules profiles. Unconfirmed characteristic edits live in the current browser tab. Confirm the assignment before exporting to carry those edits to another tab or browser.

## Final UI polish

- **Character setup → species selection → characteristics.** Review browser settings alongside the name, then continue to the species grid. Returning from the settings page or the species stage keeps the entered name. The tab also keeps an unconfirmed species selection. Confirming the species creates the character and captures its generation settings. Once a save exists, the existing Change Species action handles reconsideration and reuses recorded dice.
- **Species order.** Human appears first and is the default for a new draft. The other species are alphabetical by display name in both grids. Details remain independent of the selected species.
- **Desktop panels.** The summary, active panel, and log target 20% / 60% / 20%. They retain equal heights and independent scrolling. The active panel scrolls to its heading on stage changes. Mobile keeps its existing single-column layout.
- **Athletics.** The cards combine a concise activity description, the level increase, and the projected Stamina and Lifeblood change during Service, regular training, event skill rewards, and retirement exchanges. Details retain the full explanation and source references.

## Targeted local retest

1. On `milestone-4`, run `docker compose up --build` and open [the generator](http://localhost:2026/soc2).
2. Enter a name, open **Generation settings** from the top bar, and return. Verify the name and current settings. Check that **Adjust generation settings** also retains the name.
3. Continue to species selection. Verify Human is first and selected, and check that opening Details leaves the selection alone. Select Centaur, go back to setup, and continue again to verify the draft. Confirm, roll the modifiers, and use **Change Species** before confirming characteristics. Return to Centaur and check that the same dice and any base swaps remain.
4. At a desktop width, compare the panel sizes and independent scrolling. Try a narrower width or mobile. Resume a character at a training or retirement exchange screen to check that Athletics shows its description, level change and health preview. Open Details to compare the full reference.

## Screenshots

These captures use generated browser-test characters.

- [Stage 1 · Character setup](screenshots/milestone-4/character-setup-1280.png)
- [Stage 2 · Species selection](screenshots/milestone-4/species-picker-1280.png) and [species Details](screenshots/milestone-4/dwarf-details-1280.png)
- [Stage 3 · Characteristic assignment](screenshots/milestone-4/centaur-assignment-1280.png) and [mobile assignment](screenshots/milestone-4/centaur-assignment-390.png)
- [Desktop layout and Athletics training card](screenshots/milestone-4/athletics-training-1280.png)
- [Dedicated career preview](screenshots/milestone-4/centaur-preview-1280.png), [allowance confirmation](screenshots/milestone-4/centaur-allowance-1280.png), and [completed Centaur](screenshots/milestone-4/centaur-sheet-1280.png)
- [Dwarf spell notice](screenshots/milestone-4/dwarf-spell-sheet-1280.png) and [Revenant transformation](screenshots/milestone-4/revenant-transformation-1280.png)

## Final verification results

| Check | Result |
|---|---|
| `.venv/bin/python -m pytest -q` | 1,786 passed before and after UI polish, with two inherited Starlette deprecation warnings. |
| `.venv/bin/python -m pytest -q tests/test_soc2*.py` | 760 fantasy tests passed, including 245 non-human tests. |
| `.venv/bin/python tests/smoke_all_careers.py` | All 514 Traveller paths passed. |
| `python -m tests.soc2_browser_smoke` with Playwright and local Chromium | Human, settings and species browser flows passed at 1280×900 and 390×844. Tests covered the three setup stages, saved names, sorted species, cached rolls, Athletics at four lifepath steps, and existing resume and export flows. The three desktop panels were also checked at 960 px. |
| Docker Compose, build and offline smoke | Compose configuration passed. The hosted environment's normal build hit a TLS trust error. A temporary BuildKit secret supplied the Cloud proxy CA to pip with TLS verification enabled. The resulting image served `/`, `/soc2` and `/soc2/settings` with HTTP 200; Human and Elf save operations passed. The image retained the MIT and rules-content notices and contained no private PDFs, references or saves. |
| Historical exports | Pre-refinement Centaur, Dwarf and Revenant saves and the supplied Barbarian save retained all 80 journal receipts in total. Non-human re-exports matched apart from their new import IDs. The Barbarian retained its journal, settings and log. |
