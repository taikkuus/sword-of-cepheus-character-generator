"""Player-facing paraphrases and previews for the fantasy lifepath."""
import json
import re
from itertools import product

from app.engine import soc2 as rules
from app.engine import soc2_reference as reference

STAT_NAMES = dict(zip(rules.STATS, (
    "Strength", "Dexterity", "Endurance", "Intelligence", "Education", "Social Standing",
)))

BACKGROUNDS = {
    "Metropolis": "You grew up in a great city, where discretion and knowing people opened doors.",
    "Port Town": "Ships, workshops, and hard work shaped life around the harbor.",
    "Aristocracy": "You were raised around estates, courtly obligations, and fine company.",
    "Priestly Acolyte": "You learned among the faithful, serving a temple or religious community.",
    "Peasantry": "You grew up working the land and looking after animals.",
    "Barbaric Wastes": "You learned to read the land and make do far from settled places.",
}

SKILL_REFERENCE = json.loads((rules.DATA / "skill-reference.json").read_bytes())
SKILLS = {name: ref["short"] for name, ref in SKILL_REFERENCE.items()}


MATERIALS = {
    "Weapon": "Weapon allowance of 60 GP. Repeated weapon rewards combine.",
    "Armor": "Armor allowance of 60 GP. Repeated armor rewards combine.",
    "Endurance": "Increase Endurance by 1.",
    "Retainer": "Retainer with relevant skill 1, morale +2, and normal wage.",
    "Barding": "Referee-fitted armor for a Centaur. The career table leaves material and value unspecified (core pp. 93, 147–148).",
    "Hound": "Choose a war dog or hunting dog.",
    "Mount": "Up to 60 GP toward a mount. The referee determines available species and breeds. Repeated rewards can buy several mounts or a more expensive one.",
    "Steed": "Up to 150 GP toward a mount suited to a noble. The referee sets available species, breeds, and special qualities. Repeated rewards combine.",
    "Ally": "Gain an ally who can provide meaningful favors. Agree their identity, role, and ties to your career with the referee.",
    "Holy Symbol": "Gain a fine symbol of your faith.",
    "Instrument": "Choose scientific or healing instruments.",
    "Ship": "Gain a small galley or sailing ship. Reroll duplicates.",
    "Spell": "Learn a spell in addition to those from Sorcery skill.",
    "Familiar": "Roll to determine your familiar. Further results grant a magic item instead.",
    "Magic Item": "Gain a campaign-appropriate single-use magical item.",
    "Freehold": "Referee-defined property with potential rental income of 10 GP per month.",
    "Holding": "Referee-defined estate that earns 150 GP per season.",
    "Thieves’ Tools": "Gain equipment for picking locks and disarming traps.",
}


def describe(effects):
    """Show mechanical stakes using the same effects that drive resolution."""
    lines = []
    for item in effects:
        match item.op:
            case "choice":
                options = [f"{label}: " + (" ".join(describe(branch)) or "No additional effect.")
                           for label, branch in item.options.items()]
                lines.append(item.prompt + " " + " ".join(options))
            case "check":
                passed = " ".join(describe(item.passed)) or "No further effect."
                failed = " ".join(describe(item.failed)) or "No further effect."
                lines.append(f"{item.key} {item.target}+ check. Pass: {passed} Fail: {failed}")
            case "skill":
                lines.append(f"{item.key} +1, subject to the skill cap.")
            case "stat":
                lines.append(f"{item.key} {item.amount:+d}.")
            case "benefit":
                lines.append(f"{item.amount:+d} retirement " + ("benefit." if abs(item.amount) == 1 else "benefits."))
            case "asset":
                lines.append(f"Gain {item.key}." if item.amount == 1 else f"Gain {item.amount} × {item.key}.")
            case "gold":
                lines.append(f"Gain 1d6 × {item.amount} GP.")
            case "allies":
                lines.append("Gain 1d3 + 1 allies.")
            case "skill_minimum":
                lines.append(f"Gain {item.key} 1 if your current level is lower.")
            case "benefit_bonus":
                lines.append("Gain +1 on one future benefit roll." if item.amount == 1
                             else f"Gain +1 on {item.amount} separate future benefit rolls.")
            case "material":
                lines.append(MATERIALS.get(item.key, "Gain " + item.key + "."))
            case "spell_item" | "spirit_spell":
                lines.append("Gain one additional spell" + (" related to your spirit animal." if item.op == "spirit_spell" else "."))
            case "event_training":
                lines.append("Roll Advanced Education regardless of EDU. A capped result uses the event skill substitution.")
            case "mishap":
                lines.append("Roll d66 on the Sorcery Mishap table (core pp. 181–184).")
            case "shed_tail":
                lines.append("Your tail regrows in 2d6 weeks.")
            case "best_injury":
                lines.append("Roll injury twice and apply only the higher Effect.")
            case "worst_injury":
                lines.append("Roll twice for injury and apply only the lower Effect.")
            case "referee":
                lines.append(f"Referee determination: {item.key}.")
            case "random_item":
                lines.append("Determine a random item using the potion table.")
            case "land":
                lines.append("Gain a Freehold, or a Holding if already noble.")
            case "wager":
                lines.append("You may wager accrued benefits on a Carousing check.")
            case "injury":
                lines.append("Make an injury check.")
            case "table":
                lines.append(f"Roll on the {item.key} table.")
            case "lose_benefits":
                lines.append("Lose all accrued retirement benefits.")
            case "retire":
                lines.append("Retire after settling this term.")
            case "betray":
                lines.append("An ally becomes an enemy, or gain a new enemy.")
            case "lose_ally":
                lines.append("Lose an ally.")
    return lines


def consequences(effects, state=None):
    """A tree retains choice and check branches without flattening them into prose."""
    nodes = []
    for item in effects:
        if item.op == "choice":
            nodes.append(dict(text=item.prompt, children=[
                dict(text="Language" if name == "language" else name,
                     children=consequences(branch, state) or [dict(text="No additional effect.")])
                for name, branch in item.options.items()
            ]))
        elif item.op == "check":
            avoided = avoided_consequences(item)
            nodes.append(dict(text=check_description(item, state) if state else f"{item.key} check ({item.target}+)", children=[
                dict(text=label, children=consequences(branch, state) or [dict(text=(
                    f"Avoid {avoided}." if label == "Success" and avoided else "No additional effect."
                ))])
                for label, branch in (("Success", item.passed), ("Failure", item.failed))
            ]))
        elif item.op == "wager_roll" and state:
            nodes.append(dict(text=wager_description(item, state), children=[
                dict(text=f"Success · Keep the stake and gain {max(1, item.amount // 2)} more."),
                dict(text="Failure · Lose the stake."),
            ]))
        else:
            nodes.extend(dict(text=text) for text in describe([item]))
    return nodes


def reward_reference(label):
    if label.endswith(" equipment package budget (GP)"):
        return {"pages": "56", "description": "This allowance is for starting gear and any unspent coins. Agree on the equipment and leftover gold with the referee and record them here."}
    if label.startswith("Potion: "):
        return reference.REWARDS.get(label.removeprefix("Potion: "))
    if label.startswith("Familiar: "):
        return dict(pages="52–53, 62", description=(
            "A magically bonded animal, at least as intelligent as a young child, that can speak with its owner. "
            "The referee adjudicates species-specific abilities. One familiar is permitted. "
            "A further Familiar benefit becomes a single-use magic item."
        ))
    for prefix, pages, description in (
        ("Referee review: Spirit-animal spell choice", "45, 177", "Choose one additional known spell that fits your spirit animal. Agree its theme and the selected spell with the referee."),
        ("Ally", "52", MATERIALS["Ally"]),
        ("Enemy", "52", "A significant rival who sometimes interferes with your character's life. Work with the referee to establish their motive and connection to your career."),
        ("Magic Item", "54", "The referee chooses a campaign-appropriate single-use magic item, such as a potion. Record its name, effects, and limitations when agreed."),
        ("Retainer", "54", "A loyal companion with highest relevant skill 1 and +2 Morale. Their normal monthly salary is still owed."),
        ("Holding", "54", "A minor estate that generates 150 GP per season (600 GP per year). It grants no title. The referee determines the estate and its ties to nearby adventures."),
        ("Freehold", "54", "A minor property that may serve as a secure base or be rented for 10 GP/month. The referee determines its details."),
        ("Ship:", "54", "A small galley or sailing ship. The owner pays crew and upkeep or may sell it. Duplicate rewards are rerolled."),
        ("Weapon budget", "55", MATERIALS["Weapon"]),
        ("Armor budget", "52", MATERIALS["Armor"]),
        ("Mount budget", "54", MATERIALS["Mount"]),
        ("Steed budget", "55", MATERIALS["Steed"]),
    ):
        if label.startswith(prefix):
            return dict(pages=pages, description=description)
    return None


def success_chance(dm, target, *, natural=True, advantage=False):
    def success(raw):
        return (raw == 12) if natural and raw in (2, 12) else raw + dm >= target
    count = 3 if advantage else 2
    return sum(success(sum(sorted(faces)[-2:])) for faces in product(range(1, 7), repeat=count)) / 6 ** count


def check_description(item, state):
    characteristic = item.key in rules.STATS
    dm = rules.event_check_modifier(state, item)
    advantage = rules.event_check_advantage(state, item)
    basis = f"{STAT_NAMES[item.key]} DM" if characteristic else "unmodified" if item.key == "Unmodified" else "skill level only"
    if state.species == "troll" and item.key in rules.SOCIAL_SKILLS:
        basis = "skill level, −2 Troll social penalty"
    dice = "3d6, keep two highest" if advantage else "2d6"
    formula = dice if not dm else f"{dice} {'+' if dm > 0 else '−'} {abs(dm)}"
    probability = success_chance(dm, item.target, natural=item.key != "Unmodified", advantage=advantage)
    return (f"{item.key} check ({item.target}+) · {formula} ({basis}) · Success chance {probability:.1%}.")


def wager_description(item, state):
    dm = state.skills.get("Carousing", 0)
    benefits = "benefit" if item.amount == 1 else "benefits"
    formula = f"2d6 + {dm}" if dm else "2d6"
    return (f"Carousing check (8+) · {formula} · Success chance {success_chance(dm, 8):.1%}. "
            f"You are wagering {item.amount} {benefits}.")


def avoided_consequences(item):
    if item.passed:
        return ""
    consequences = {
        "injury": "injury", "worst_injury": "injury", "retire": "forced retirement",
        "lose_benefits": "the loss of your accrued benefits", "lose_ally": "the loss of an ally",
    }
    avoided = [
        "the loss of retirement benefits" if effect.op == "benefit" and effect.amount < 0
        else f"a drop in {effect.key}" if effect.op == "stat" and effect.amount < 0
        else consequences.get(effect.op, "")
        for effect in item.failed
    ]
    return " and ".join(dict.fromkeys(filter(None, avoided)))


STAT_OUTCOME = re.compile(
    r"(?:(?:(?:Training raised|Injury reduced|Aging reduced) )?([A-Z]{3}) (?:to|is now) (\d+)"
    r"|([A-Z]{3}) increased by (\d+))\."
)


def record_history(history, previous_stats, entries, check):
    """Attach proven transitions to display entries during deterministic replay."""
    for entry in entries:
        match = STAT_OUTCOME.fullmatch(entry.text)
        if match:
            absolute_key, score, relative_key, amount = match.groups()
            key = absolute_key or relative_key
            if key in previous_stats:
                before = previous_stats[key]
                after = int(score) if absolute_key else before + int(amount)
                history[entry.id] = change(key, before, after)
                previous_stats[key] = after
        if check and entry.text == f"{check.key} check" and entry.success:
            avoided = avoided_consequences(check)
            if avoided:
                history[entry.id] = {"avoidance": avoided}


def roll_step(state):
    if not state.queue or state.pending:
        return None
    item = state.queue[0]
    if item.op == "check":
        return f"Roll {item.key} check", check_description(item, state)
    if item.op == "table":
        return f"Roll {item.key} event", f"Roll 2d6 on the {item.key} event table to see what happens."
    if item.op == "aging_roll":
        species_bonus = state.species_rules.aging
        adjustment = f" + {species_bonus} from {state.species_rules.name}" if species_bonus else ""
        return "Roll aging", (
            f"Roll 2d6 − {len(state.terms)} completed terms{adjustment}. A result of 1 or higher has no effect. "
            "A result of 0 or lower reduces characteristics and may trigger an aging crisis."
        )
    if item.op in {"injury", "worst_injury", "best_injury"}:
        dm = rules.modifier(state.characteristics["END"])
        martial = int(state.career_rules.martial)
        return ("Roll injury check" if item.op == "injury" else f"Roll injury check {len(state.injury_candidates) + 1} of 2"), (
            f"Roll 2d6 with {dm:+d} Endurance DM and {(-martial):+d} career DM against 8. "
            "Effect is the modified roll minus 8. It determines the severity. Injury reductions have a minimum score of 1."
        )
    if item.op == "event_training":
        return "Roll Academic training", "Roll 1d6 on the career’s Advanced Education table regardless of EDU."
    if item.op == "shed_tail":
        return "Roll tail regrowth", "Roll 2d6 weeks until your tail grows back."
    if item.op in {"mishap", "mutation", "corruption_weakness"}:
        from app.engine.soc2_mishaps import LABELS
        return f"Roll {LABELS[item.op]}", "Roll d66 and any immediate consequence dice."
    if item.op == "mishap_result":
        return "Roll magical damage", "Roll the damage from the Mishap for the referee to resolve."
    if item.op == "injury_detail":
        return "Roll injury detail", "Roll 1d6 to identify the lasting injury."
    if item.op == "crisis":
        depleted = ", ".join(rules.depleted_characteristics(state))
        chance = success_chance(0, 6, natural=False)
        return "Roll aging crisis", (f"{depleted} reached zero. Roll unmodified 2d6 against 6. Survival chance {chance:.1%}. "
                                     "Survival restores every depleted characteristic to 1 and forces retirement. Failure is fatal.")
    if item.op == "wager_roll":
        return "Roll Carousing wager", wager_description(item, state)
    if item.op == "familiar":
        return "Roll familiar", "Roll two dice on the familiar table to identify the creature."
    if item.op == "random_item":
        return "Roll for a potion", "Roll the group and entry on the core potions table."
    if item.op == "material_roll":
        return "Reroll material benefit", "Roll again on the career material table. This costs no additional benefit."
    if item.op == "gold":
        return "Roll treasure", f"Roll 1d6 and multiply it by {item.amount} to find the amount of gold."
    if item.op == "allies":
        return "Roll for allies", "Roll 1d3 and add 1 to find how many allies you gain."
    return None


def stat_preview(characteristics, effects):
    changes = []
    for item in effects:
        if item.op in {"aging_reduce", "injury_reduce", "stat"}:
            before = characteristics[item.key]
            after = max(0 if item.op == "aging_reduce" else 1,
                        before + (item.amount if item.op == "stat" else -item.amount))
            changes.append(change(item.key, before, after))
    return changes


def change(key, before, after):
    return dict(key=key, before=before, after=after,
                before_dm=rules.modifier(before), after_dm=rules.modifier(after))


def narrative(entry, state=None):
    if not entry.dice or not entry.text.endswith(" table"):
        return None
    table = entry.text.removesuffix(" table")
    tables = state.rules.tables if state else rules.RULES.tables
    if entry.total not in tables.get(table, {}):
        return None
    row = tables[table][entry.total]
    description = row.description or rules.HUMAN_RULES.tables[table][entry.total].description
    return dict(table=table, title=row.title, description=description,
                effects=describe(row.effects), consequences=consequences(row.effects))


def scene_view(state):
    scene = state.scene
    if not scene:
        return None
    entries = state.log[scene.first_entry - 1:]
    scenes = [dict(entry_id=entry.id, **details) for entry in entries
              if (details := narrative(entry, state))]
    step = roll_step(state)
    check = state.queue[0] if step and state.queue[0].op == "check" else None
    return dict(
        kind=scene.kind, first_entry=scene.first_entry, events=scenes,
        step=step, step_outcomes=consequences([check], state)[0]["children"] if check else [],
        choices={
            label: stat_preview(state.characteristics, effects)
            for label, effects in state.pending.options.items()
        } if state.pending else {},
        choice_text={label: describe(effects) for label, effects in state.pending.options.items()} if state.pending else {},
        choice_details={label: consequences(effects, state)
                        for label, effects in state.pending.options.items()} if state.pending else {},
        choice_extras={label: consequences(
            [item for index, item in enumerate(effects)
             if item.op not in {"stat", "aging_reduce", "injury_reduce"} and not (index == 0 and item.op == "skill")],
            state,
        ) for label, effects in state.pending.options.items()} if state.pending else {},
        changes=[
            change(key, before, state.characteristics[key])
            for key, before in scene.before_stats.items() if state.characteristics[key] != before
        ],
    )


def catalog():
    return dict(
        stats=STAT_NAMES, backgrounds=rules.RULES.backgrounds, background_text=BACKGROUNDS,
        skills=SKILLS, skill_reference=SKILL_REFERENCE, traits=rules.RULES.traits, materials=MATERIALS,
        trait_reference={key: item.model_dump() for key, item in reference.TRAITS.items()},
        spell_reference={key: item.model_dump() for key, item in reference.SPELLS.items()},
        careers=[career.model_dump() for career in rules.SPECIES_RULES.careers],
        species={key: definition.model_dump() for key, definition in rules.SPECIES.items()},
    )


def training_rows(state: rules.State):
    phase = state.phase
    if phase not in {"service", "switch_service", "train"}:
        return {}
    tables = rules.training_tables(state) if phase == "train" else {"Service": state.career_rules.service}
    output = {}
    for table, skills in tables.items():
        rows = []
        for skill in skills:
            current = state.skills.get(skill)
            if phase == "switch_service":
                reason = f"Already known at level {current} · reroll" if current is not None else ""
                resulting = 0
            elif phase == "service":
                reason = f"Already known at level {current} · reroll" if (current or 0) >= 1 else ""
                resulting = 1
            else:
                reason = "At the skill cap · reroll" if (current or 0) >= rules.cap(state, skill) else ""
                resulting = (current or 0) + 1
            if skill in state.species_rules.prohibited_skills:
                reason = f"{state.species_rules.name} cannot learn {skill} · reroll"
            rows.append(dict(skill=skill, current=current, resulting=current if reason else resulting, reason=reason))
        output[table] = rows
    return output


def rank_details(state: rules.State):
    rolls = {row.text: row for row in state.log if row.dice and row.text.endswith("rank modifier")}
    details = {}
    for career in state.rules.careers:
        if career.id not in state.ranks:
            continue
        rank = state.ranks[career.id]
        titles = rules.RANK_TABLES["titles"][career.id]
        index = titles.index(rank.base) + rank.modifier + rank.promotions
        row = rolls[f"{career.name} rank modifier"]
        details[career.id] = dict(dice=row.dice, total=row.total, bounded=index < 0 or index >= len(titles))
    return details
