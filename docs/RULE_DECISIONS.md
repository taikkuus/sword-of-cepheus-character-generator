# Rules decisions and open source checks

Use the 2024 core second edition as the default. The condensed v1.1 guide is secondary and its variants require explicit, persisted selection when implemented. Neither PDF was available for this milestone. References below are printed-page ranges from the project brief and need direct source verification.

| Topic | Working direction from the brief | Source check or unresolved behavior |
| --- | --- | --- |
| Background skills | Core grants one associated skill at 1. The condensed guide also grants the other two at 0. Preserve absent and zero as distinct states. | Verify core pp. 27–35 and worked example pp. 72–73. Confirm overlap with starting Service skill increments and verify all background options before encoding. |
| Rank | Optional core rule derived from SOC with a random adjustment and promotion linked to benefit spending. Condensed uses SOC plus terms. | Verify core pp. 34–35, Noble distinctions, modifier/boundary behavior and benefit-spending order. Defer to a later milestone. |
| Event effects | Use typed effects and continuations with one application per ID. Use event-specific checks and record how the dice and choices produced the result. | Verify core p. 29 and pp. 36–51 against natural 2/12, nested choices, forced exits and exact rewards. The brief flags Barbarian event 10 as a condensed change from +1 Benefit to +1 SOC; verify both texts. |
| Skill caps | First-term ceiling of 2 and final total at most INT + EDU per brief. Individual cap of 3 is an optional recommended core rule and standard in condensed. | Verify pp. 27–35 and 72–73. Determine first-term event overflow, what counts toward the total, when reductions happen, and ordering with traits and optional packages. |
| SOC relationships | Represent relationships with provenance and resolve the core wording before granting automatic relationships. | Compare contacts and allies language on pp. 25 and 52. Avoid granting both from the same SOC contribution pending a ruling. |
| Allocation and advancement | Core defaults to fixed array. Training uses total term number; one normal pick may buy a characteristic increase per term. | Verify array, optional point allocation bounds, raw EDU threshold timing and ordering of initial Service, normal training and events on pp. 14–35. |
| Aging and injury | Separate aging choice/crisis from event injury and preserve unresolved choices. | Verify pp. 58–71 for result thresholds, injury effect ranges and the retirement/death sequence. Determine handling below aging result −6 before extending terms. |
| Career exit and benefits | Ledger records earned, adjusted and spent rolls by source and career, including changes from events. | Verify pp. 27–35 and 52–57 for first roll attribution, which balance absorbs switch/event costs, forced exit ordering, package spending, duplicates and spending limits. Defer optional switching until settled. |
| Finalization | Validate traits, derived values and equipment against verified inputs. | Check pp. 52–71 and 143–176 for prerequisites/effect ordering, gold, equipment and referee descriptors. Record a manual resolution where the rules explicitly leave a decision to the table. |

Record the chosen ruling, exact citation, profile, rationale and regression cases here before implementing an ambiguous rule. Keep unrestricted architectural tests synthetic and clearly labeled until the source gate is met.

## Milestone 1 implementation decisions

The project-provided rules handoff supersedes the Milestone 0 source gate for this slice. Page references are from that handoff. The underlying PDFs were not independently checked.

| Topic | Implemented interpretation |
| --- | --- |
| Core and options | Fixed allocation, selected training and four-year terms are core defaults. Rolled allocation and the recommended level-3 cap are explicit, persisted opt-ins. The milestone requires at least one term and limits progression to seven. Zero-term creation and the 42-point option are deferred. |
| Service and training (pp. 27–33) | Preserve the background skill and require selecting a Service skill below 1. Melee/Melee Combat and Carouse/Carousing are represented by Melee and Carousing. Check EDU against the current score. Apply a hard level-2 ceiling to first-term training and event rewards. Redirect capped event rewards to a selected eligible nonmagical skill and exclude capped skills from ordinary training or benefit purchases. |
| Event checks (pp. 14, 26, 29, 37, 49–51) | Natural 2/12 overrides apply to event task checks. Injury uses numerical Effect even on natural extremes. Raw table, treasure, aging and crisis rolls use their own results. Heroism grants one benefit on either branch. An unusual event can grant magical skills; later purchases may improve a magical skill already granted by that event. |
| Aging and injury (pp. 70–71) | If one aging resolution reduces multiple characteristics to zero, roll one crisis check for the resolution and restore all affected scores to 1 on survival. A non-aging physical loss has a floor of 1. Result −6 is implemented and tested directly; the seven-term limit makes it unreachable with the normal dice. |
| Benefits (pp. 30–35, 52–58) | Credit the career's initial benefit on entry and credit each term before the event so the same term can forfeit its roll. Apply losses against the current balance with a zero floor. Forced retirement settles the term before opening remaining benefits. If a Village loss offers an ally or benefit, offer the payable option when only one exists. |
| Relationships and languages (pp. 25, 49–52) | Reserve one contact allowance per positive final SOC DM pending the allies/contacts wording review. Loss or betrayal targets the most recent eligible ally where more than one exists, and betrayal creates just one enemy. Track languages and campaign-specific rewards as referee entitlements. Campaign language names, individual NPCs, land details and magic-item stats are left to the table. |
| Traits and skill budget (pp. 31, 33, 58–60) | Prefer the explicit master table over the handoff's conflicting shorthand formula. Validate prerequisites after player-directed skill reductions. If the eight-trait catalog cannot fill every slot, preserve the remaining slots as referee entitlements. Combat effects are outside character creation. |
| Deferred rules | Variable term length, career changes, rank, group packages, condensed variants, and the optional Rogue/Vagabond continuation after City expulsion require separate scope. Full equipment selection and magical progression are deferred. |

Before redistribution, verify applicable rules-content licensing and attribution against the actual core notices and condensed-reference notices. The software retains the upstream MIT notice.

## Milestone 2 source corrections

The core and condensed PDFs were directly checked for Milestone 2. See the [source inventory, discrepancy table, and tests](MILESTONE_2.md). The core governs new `human-2` characters. The earlier rulings stay in effect when replaying saved `barbarian-1` characters. Core and condensed rank, background skill, random-training, and alternative Hero reward differences are retained as candidates for optional future rules.

### Final Milestone 2 verification

Core p. 37 gives a Barbarian +1 END on material roll 3. The `human-2` definition inherited the Milestone 1 label `Endurance`, which its generic resolver treated as an item. New `human-3` characters receive the characteristic increase. Original saves, including in-progress `human-2` characters, continue under the version they were created with. The documented interpretations for Relic, the barrister, spirit-animal spells, skill overflow, aging crises, SOC relationships, zero-term traits, and the benefit formula remain applicable. See [Milestone 2 final verification](MILESTONE_2_VERIFICATION.md).

## Milestone 2.1 reference and acquisition decisions

Core pp. 58–69 and 177–231 govern the full trait and spell catalogs. New `human-4` characters can acquire the full set of traits. The previous rules profiles keep their original outcomes and trait choices. Spell category groups organize the reference and impose no additional character creation restriction. The referee adjudicates Shaman spirit-animal spell themes (p. 45). The generator records the entitlement and agreed notes.

Prophecy refers to a spell called *Prophetic Trance* (p. 66) without a matching spell entry. The weekly use and exemption from a Sorcery roll or mishap are recorded. Its missing procedure stays with the referee. A Signature Weapon must be an identified item the character owns (p. 68). An unspent allowance is not a specific item. A player can defer their remaining selections if a referee-defined item is needed. See the [Milestone 2.1 report](MILESTONE_2_1.md) for citations, testing, and compatibility.

## Milestone 3 generation options

Core pp. 24–35 and p. 70 govern the optional lifepath. The Condensed Guide supplies Roll training as an opt-in. The engine uses core printed career rows for dice. See the [Milestone 3 report](MILESTONE_3.md) for the rolled skill retry, empty career benefit pool, point allocation and rank boundary rulings, with fixtures for those cases.

### Milestone 3 final acceptance

| Mechanic | Source and decision |
|---|---|
| Starting point allocation | Core p. 26 supplies the 42-point option. The approved project bounds for `human-6` are 2–12 per starting characteristic and a total of 42. Post-assignment changes use the rules governing their effects. `human-5` retains its original allocation rules. |
| Equipment packages | Core pp. 31, 52 and 37–48 supply the retirement procedure and career packages. The approved project ruling allows one package per distinct career, paid from that career's benefits. Returning to a career keeps its purchase history. Existing skill exchange limits and ordering still apply. `human-5` retains the original character-wide package limit. |
| Campaign packages | Core p. 32 includes Battle in the Military package. The other four printed packages match the existing data. `human-5` keeps its original selections and availability for replay. Party-wide availability is coordinated by the players and referee. |
| Variable terms | The core checklist and workflow on p. 29 identify 1d6 years as an official option. 2d3 years remains a project option. |
| Trait batches | Core pp. 58–69 governs trait requirements and rewards. Batch confirmation preserves selection order and uses the existing per-trait scenes. The engine checks eligibility again after each scene, keeps an invalidated entitlement available, and records the reason when a replacement is needed. |
| Versioning and references | Save schema 2 remains compatible with old journals, including in-progress `human-5` saves. New characters use `human-6`. Core skill references were audited against pp. 17–23, with related pages cited alongside each skill. See [Milestone 3 verification](MILESTONE_3.md#verification-results). |

## Milestone 4 species decisions

The [Milestone 4 coverage matrix](MILESTONE_4.md) identifies all twelve player options on core pp. 74–99. Non-human species replace the background skill and subtract one trait (p. 74). Revenants use a human career and apply the transformation after benefit spending (pp. 96–97). Characteristic generation validates base scores before species adjustments. Dedicated career equipment uses a referee allowance at gold result 3 (p. 56). Dedicated rank remains a referee decision because pp. 34–35 provide only human career titles. Schema 2 retains existing profiles and adds `species-1` for new characters selected through the browser. See the report for scoped interpretations of injuries, aging, language, hazards and Mishaps.

### Non-human acceptance rulings

Dwarves may train Alchemy and Artifice and enter eligible human careers with referee permission. Core p. 80 bars acquiring Sorcery. Initial and new-career Service and regular training retain the printed dice rows and reroll a prohibited result without spending a pick. Event reward choices omit Sorcery. A direct prohibited award goes to referee review without a substitute. An untrained generation check uses DM +0. A known-spell entitlement is a separate award and remains selectable. Core pp. 177–180 permit learning spells while unskilled. How a Dwarf uses earned spells during play remains with the referee. Traits still require their printed prerequisites.

A Revenant keeps the general non-human background and trait rules (p. 74) through the human career. Its abilities and characteristic changes apply once after benefit spending (pp. 96–97). Injury reductions and other lifepath changes carry forward. The unfinished mission remains an editable referee entitlement. Dedicated career starting allowances follow p. 56, using the career's gold row 3 amount for referee-approved gear and leftover coins. The amount is recorded separately from spendable gold. See the [Milestone 4 report](MILESTONE_4.md).
