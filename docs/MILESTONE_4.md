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
- The Centaur description calls for +1d6 to STR and END (p. 92). This implementation uses two independent rolls before assignment and retains the base array and bonus dice when reconsidering species before confirming characteristics.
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

## Local acceptance

1. From `milestone-4`, run `docker compose up --build` and open `http://localhost:2026/soc2`. The Traveller route is `http://localhost:2026/`.
2. Start a fixed-array **Centaur** with rank enabled. Inspect the STR and END dice, preview career gear, and test an export and import during an event. Compare the final career and innate abilities.
3. Start a **Dwarf** with Roll training and enable the referee’s human-career option. Preview Sorcerer, verify the Sorcery reroll and confirm you can still learn Alchemy and Artifice.
4. Start a **Gnome** to test innate spells alongside career spell rewards. Start a **Revenant** to check that the mechanical transformation waits for the last benefit and adds an unfinished mission note.
5. Start an **Elf** or **Antediluvian** with variable terms to check the fourth-term age screen and the species aging DM. Open a historical Human export and compare its settings and outcomes.

## Screenshots

These captures use generated browser-test characters.

- [Species picker](screenshots/milestone-4/species-picker-1280.png)
- [Centaur characteristic assignment](screenshots/milestone-4/centaur-assignment-1280.png) and [mobile assignment](screenshots/milestone-4/centaur-assignment-390.png)
- [Dedicated career preview](screenshots/milestone-4/centaur-preview-1280.png)
- [Completed Centaur sheet](screenshots/milestone-4/centaur-sheet-1280.png)

## Verification results

| Command or check | Result |
|---|---|
| `.venv/bin/python -m pytest -q` | 1,541 passed on merged main. 1,781 passed with Milestone 4, with two inherited Starlette deprecation warnings. |
| `.venv/bin/python -m pytest -q tests/test_soc2*.py` | 755 fantasy tests passed. |
| `.venv/bin/python -m pytest -q tests/test_soc2_species.py` | 240 independent non-human tests passed. This includes full lifepaths for all twelve non-human species, all eleven dedicated career tables, and each dedicated retirement outcome. |
| `.venv/bin/python tests/smoke_all_careers.py` | 514 Traveller paths passed, zero failures. |
| `SOC2_SCREENSHOTS=/tmp/soc4-screens PYTHONPATH=.:/tmp/cepheus-m0-browser CHROMIUM_PATH=/usr/bin/chromium .venv/bin/python -u -m tests.soc2_browser_smoke` | Existing human and new species browser flows passed at 1280×900 and 390×844. The Centaur flow covered in-progress choices, the completed sheet and reimport. The Halfling flow covered an aging crisis and mandatory retirement. |
| `docker compose config -q` | Passed. |
| `docker build --secret id=proxy_ca,src=/etc/ssl/certs/ca-certificates.crt -f /tmp/soc21.Dockerfile -t soc2-milestone4 .` | Passed after the default build encountered the Cloud proxy certificate. The temporary Dockerfile mounted the proxy CA for pip with TLS verification enabled. |
| `docker run --network none --rm --entrypoint python -i soc2-milestone4 - < /tmp/soc4-docker-smoke.py` | Passed. `/`, `/soc2`, and `/soc2/settings` returned HTTP 200. Tested human creation and deletion, plus Elf creation, adjustment and career eligibility. The image retained the license notices and excluded private references and saves. |
| Historical export | The supplied `barbarian-1` export retained its original settings, log and all 35 journal entries on round trip. |
