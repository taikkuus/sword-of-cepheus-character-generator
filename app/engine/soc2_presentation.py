"""Player-facing paraphrases and previews for the fantasy lifepath."""
import re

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

SKILLS = {
    "Alchemy": "Prepare and understand alchemical substances.",
    "Animals": "Handle, care for, and work with animals.",
    "Archery": "Use bows and other ranged weapons covered by the skill.",
    "Artifice": "Work with enchanted objects and magical craft.",
    "Athletics": "Climb, swim, run, and throw weapons. Each level adds 1 Stamina and 2 Lifeblood.",
    "Artillery": "Operate siege weapons such as ballistae and catapults.",
    "Insight": "Notice evidence, interpret behavior, and draw conclusions.",
    "Jack o’ Trades": "Reduce the untrained penalty by one per level, to a maximum of 3. This skill cannot improve after generation.",
    "Natural Philosophy": "Study nature and investigate scientific principles.",
    "Steward": "Look after guests and passengers, cook, and observe formal etiquette.",
    "Battle": "Understand battlefield tactics and military operations.",
    "Carousing": "Make connections and pick up information through social gatherings.",
    "Craft": "Make or repair things with the tools of a trade.",
    "Deception": "Mislead others, hide your intentions, or sustain a false story.",
    "Govern": "Administer communities, organizations, and their affairs.",
    "Healing": "Treat the sick and tend wounds.",
    "Leadership": "Organize and direct others under pressure.",
    "Liaison": "Negotiate and navigate social or institutional customs.",
    "Melee": "Fight at close quarters with melee weapons.",
    "Religion": "Understand faiths, rites, and religious customs.",
    "Riding": "Handle a mount while traveling or under pressure.",
    "Scout": "Reconnoiter terrain and look for threats or routes.",
    "Sneak": "Move or hide without attracting attention.",
    "Sorcery": "Understand and practice spellcasting.",
    "Streetwise": "Find information and contacts in an urban setting.",
    "Survival": "Find shelter, food, and a route through hostile terrain.",
    "Watercraft": "Handle boats and travel on water.",
}


MATERIALS = {
    "Weapon": "Weapon allowance of 60 GP. Repeated weapon rewards combine.",
    "Armor": "Armor allowance of 60 GP. Repeated armor rewards combine.",
    "Endurance": "Increase Endurance by 1.",
    "Retainer": "Retainer with relevant skill 1, morale +2, and normal wage.",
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


def success_chance(dm, target, *, natural=True):
    def success(raw):
        return (raw == 12) if natural and raw in (2, 12) else raw + dm >= target
    return sum(success(a + b) for a in range(1, 7) for b in range(1, 7)) / 36


def check_description(item, state):
    characteristic = item.key in rules.STATS
    dm = (rules.modifier(state.characteristics[item.key]) if characteristic
          else state.skills.get(item.key, 0))
    basis = f"{STAT_NAMES[item.key]} DM" if characteristic else "skill level only"
    formula = "2d6" if not dm else f"2d6 {'+' if dm > 0 else '−'} {abs(dm)}"
    return (f"{item.key} check ({item.target}+) · {formula} ({basis}) · "
            f"Success chance {success_chance(dm, item.target):.1%}.")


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
        return "Roll aging", (
            f"Roll 2d6 − {len(state.terms)} completed terms. A result of 1 or higher has no effect. "
            "A result of 0 or lower reduces characteristics and may trigger an aging crisis."
        )
    if item.op in {"injury", "worst_injury"}:
        dm = rules.modifier(state.characteristics["END"])
        martial = int(state.career_rules.martial)
        return ("Roll injury check" if item.op == "injury" else f"Roll injury check {len(state.injury_candidates) + 1} of 2"), (
            f"Roll 2d6 with {dm:+d} Endurance DM and {(-martial):+d} career DM against 8. "
            "Effect is the modified roll minus 8. It determines the severity. Injury reductions have a minimum score of 1."
        )
    if item.op == "injury_detail":
        return "Roll injury detail", "Roll 1d6 to identify the lasting injury."
    if item.op == "crisis":
        depleted = ", ".join(key for key, score in state.characteristics.items() if score == 0)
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
        skills=SKILLS, traits=rules.RULES.traits, materials=MATERIALS,
        trait_reference={key: item.model_dump() for key, item in reference.TRAITS.items()},
        spell_reference={key: item.model_dump() for key, item in reference.SPELLS.items()},
        careers=[career.model_dump() for career in rules.HUMAN_RULES.careers],
    )
