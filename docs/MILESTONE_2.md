# Milestone 2 · Standard human careers

## Source inventory

Both reference PDFs were read from private attachments outside the checkout. The core rulebook is the primary source. Printed pp. 24–35 specify generation, pp. 37–48 define all twelve career tables in the order shown below, pp. 49–51 define shared events, pp. 52–57 cover benefits and packages, pp. 58–69 cover traits, and pp. 70–71 cover injury and aging. The condensed guide pp. 4–6 and 8–22 identifies supplementary options and the martial classification. Its revised tables and prose do not replace core.

| Career | Core page | Entry | Dependencies beyond ordinary skill and characteristic checks |
|---|---:|---|---|
| Barbarian | 37 | Open | Martial injury modifier and benefit adjustment |
| Commoner | 38 | Open | Benefit-roll modifier and named level-1 reward |
| Noble | 39 | SOC 10+ | Martial injury, accept or refuse a duel, Steed and Holding |
| Pirate | 40 | Open | Martial injury, optional dealings, benefit-roll modifiers, Ship, and an undefined Navigation skill |
| Priest | 41 | Open | Event-granted Sorcery and Holy Symbol |
| Rogue | 42 | Open | Martial injury, alternative legal representation, benefit wager, Thieves’ Tools |
| Sailor | 43 | Open | Martial injury, Jack o’ Trades, Ship |
| Scholar | 44 | EDU 8+ | Two injury rolls retaining the lower Effect, two separate benefit modifiers, instruments, and event-granted Sorcery |
| Shaman | 45 | END 8+ | Spirit-animal spell reward, additional spell or item choice |
| Soldier | 46 | Open | Martial injury and Steed |
| Sorcerer | 47 | INT 8+ | Variable check target, spell allowance, familiar rolls, random magical item |
| Vagabond | 48 | Open | Jack o’ Trades and magical item |

No human career requires a separate qualification throw or automatic characteristic adjustments. Apply the core's two spells per final Sorcery level and add event/benefit spells separately (pp. 45, 47, 54, 177). Use the familiar table on p. 53. Use the published core event conditions where the condensed version omitted a failure clause, such as Sorcerer 6.

### Source ambiguities

Core p. 42 gives the Rogue a barrister option without specifying a fee or outcome. It requires referee resolution. Core p. 40 mentions Navigation in one Pirate event, but the skill catalog has no separate Navigation skill. Watercraft explicitly covers navigation (p. 22). The project treats Navigation as a Watercraft specialty for that reward. The core does not say how to handle an adjusted d6 payout above 6. The project uses row 6, with at most one +1 modifier per paid roll. For a repeated Ship result the same benefit rerolls without a second charge. A named level-1 reward is a floor. Normal incremental event rewards still increase a learned skill. The Sorcerer Relic event specifies a random magical item without specifying a tier. This uses the core's single-use material reward guidance (p. 54) and random potion table (pp. 285–287). Other unspecified magic-item rewards remain referee-selected entitlements.

## Scope and save compatibility

All twelve rows in the source inventory are playable as single-career human lifepaths. The app exposes prerequisites and career data on the selection grid and renders event effects through one engine. Training and benefit table order is retained. Spell selection is part of finalization. An event-granted spell adds to the final Sorcery allowance even without Sorcery levels. A Shaman's thematic award is selected with player/referee confirmation because the core doesn't specify a spirit-animal spell mapping. The system records the chosen spell. Potion effects, magical casting, item prices beyond allowances, ongoing expenses, and other post-creation mechanics remain for 2.1. The optional single Rogue or Vagabond term after City Crime remains a referee option outside the current single-career flow. Optional rank, career changes, variable training rolls, campaign packages, points, non-human careers, the remaining traits, and additional export formats are deferred.

New creation uses save schema 2 with data version `human-3`. The final verification corrected Barbarian material roll 3. Earlier `human-2` characters keep their original data and journal replay. See the [final verification report](MILESTONE_2_VERIFICATION.md). Imports and resumes of `barbarian-1` use the original profiles and journal replay boundaries, including the existing schema 1 migration. New snapshots carry a matching state profile. Existing characters do not gain retroactive rewards or lose previous choices. Source-corrected event descriptions can be shown for old rolls without changing their recorded effects. The one supplied Barbarian export in this checkout replayed with the original age, characteristics, and log. The named Thorgar Ironhide, Barbara, and BarBrian exports were not available as separate fixtures.

## Rules discrepancy and correction summary

| Mechanic | Core printed page(s) | Previous behavior or handoff | Current rules profile | Regression coverage in `tests/test_soc2_human.py` |
|---|---|---|---|---|
| Entry and Service | 27–29, 37–48, 72 | Barbarian only | Four raw-score prerequisites and all core training tables. Existing background skill stays at 1. Returning to assignment removes the uncommitted background skill without rerolling. | `test_qualifications_and_initial_setup_navigation`, career branch sweep |
| Event checks and outcomes | 14, 29, 37–51 | Barbarian/shared only; target always 8 | Actual targets and effects, including firing conditions and failed checks. Sorcerer 6 loses one benefit on failure. Scholar and Pirate event spells use explicit table grants. | `test_each_career_event_and_its_branches`, `test_modern_pending_career_save_and_retry`, `test_sorcerer_religion_familiar_and_spells` |
| Injury and aging | 44, 51, 70–71 | Unusual injuries apply both; no Scholar comparison | Scholar persists both rolls and applies only the worse Effect. Unusual event injuries still both apply. Multiple zeroes share the documented single survival check. | `test_scholar_worst_injury_records_both_but_applies_one`, `test_human_aging_crisis_requires_acknowledgment_and_cannot_resume_career`, shared branch sweep |
| Skill caps | 20, 29, 33 | Level-cap overflow excluded magical alternatives and had no Jack o’ Trades rule | Jack o’ Trades is capped at 3 in every profile option for new characters. At the optional level 3 cap, award another legal skill, including magic. As a project interpretation, first-term overflow also redirects while enforcing the hard level 2 cap. The same redirection applies when a Jack o’ Trades award hits its independent cap. | `test_jack_and_optional_cap_redirect_to_any_eligible_skill` and existing cap tests |
| Benefit order | 30, 52, 56–57, 73 | Flexible spending order | Preserve one initial benefit plus one per term, modified by events. Decide skill exchanges before the first random benefit roll. A package uses one cash allowance and supplies the fixed kit and listed change, including silver or copper where applicable. The p. 73 worked example undercounts benefits relative to the checklist. | `test_each_career_gold_material_and_package`, `test_benefit_bonus_applies_once_and_duplicate_ship_is_free`, browser flow |
| Retirement skill eligibility | 30 | New magical skills were excluded from benefit purchases | Core permits adding a new skill while respecting the one-exchange limit and applicable caps. Career table eligibility remains specific to term training. | Gold/material/package sweep, skill exchange browser flow, inherited replay tests |
| Material benefits and bonus rolls | 38–48, 52–57 | Barbarian results only | Apply all table results, one +1 per selected roll, appropriate budgets, repeat ships without paying twice, and convert duplicate familiars. Material details left to campaign choice are recorded as entitlements. | Material sweep, bonus, ship, and familiar regressions |
| Magic at finalization | 45, 47, 52–54, 177 | Magical rewards were referee notes | Choose known spells, with two per final Sorcery level and additional awards. Familiar species are rolled. | `test_sorcerer_religion_familiar_and_spells`, Sorcerer browser flow |
| Languages and relationships | 22, 25, 51–52 | Only event and EDU-based languages recorded | Add a renameable standard human language plus EDU and event languages. Retain the existing SOC contacts ruling. Noble career determines the Holding branch of the Noble Parentage event. | Sorcerer finalization, shared event sweep, browser naming |
| Event description and trait effects | 37–51, 58–60 | Several narratives changed the circumstances or gave only flavor summaries | Active scenes use complete mechanical branches and faithful paraphrases. History retains concise outcomes. Existing eight traits display procedures and restrictions. | Career/shared sweeps and the desktop/mobile browser check |

The release notices are in [licenses/RULES-CONTENT.md](../licenses/RULES-CONTENT.md) and [licenses/OGL-1.0a.txt](../licenses/OGL-1.0a.txt). The MIT notice remains in place. The public-use naming, compatibility claims, and inherited Traveller content still warrant human review. Private documents and full extracts are excluded from repository content and the application image.

## Running locally

Run `docker compose up --build` and open `http://localhost:2026/soc2`. For Python 3.12 setup and the save directory, see [Milestone 1](MILESTONE_1.md). The inherited Traveller application remains available at `/`.

## Initial Milestone 2 verification

- `.venv/bin/python -m pytest -q` passed 1,374 tests with two inherited deprecation warnings.
- `.venv/bin/python -m pytest -q tests/test_soc2_human.py -k 'each_career or each_shared'` passed 248 fantasy cases covering every career and shared event row, and all six benefit rolls for each career. Branch checks explore explicit choices and successful and failed rolls.
- `.venv/bin/python tests/smoke_all_careers.py` passed all 514 inherited Traveller paths.
- `PYTHONPATH=. CHROMIUM_PATH=/usr/bin/chromium .venv/bin/python tests/soc2_browser_smoke.py` passed at 1280×900 and 390×844 with Playwright available. Both viewport runs included the four-term Barbarian flow and a complete Sorcerer lifepath with spell selection.
- Compose configuration passed. A local Docker build used a temporary BuildKit CA mount to retain Cloud TLS verification. The disposable container served `/soc2` with networking disabled, created a `human-2` character, and contained the MIT and OGL notices with no reference PDFs.
