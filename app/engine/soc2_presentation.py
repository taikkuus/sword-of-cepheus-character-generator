"""Player-facing paraphrases and previews for the fantasy lifepath."""
from app.engine import soc2 as rules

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

TRAITS = {
    "Awareness": "Gain Advantage (roll 3d6, keep the best two) on Scout throws to avoid surprise. The usual untrained penalty still applies if you lack Scout. Does not help when setting an ambush.",
    "Armor Piercing": "Ignore the target’s armor on a melee hit with Effect +6 or higher.",
    "Backstab": "Against an unaware target in melee, roll with Advantage and add 1d6 damage to the attack.",
    "Blind Fighting": "Melee attacks have no dim-light penalty. In complete darkness, take only a −1 penalty to hit.",
    "Beast Friendship": "Roll with Advantage on Animals or Natural Philosophy checks to identify flora and fauna. Animal retainers can serve with morale +2.",
    "Berserker": "When injured in combat and still conscious, you can rage until the encounter ends. Your melee attacks gain +1 to hit and +2 damage, and enemies gain +1 to hit you. A later encounter requires a new injury to trigger it.",
    "Combat Healer": "Spend a combat action and pass Healing/INT 8+ to revive an unconscious wounded character. They remain wounded and prone, and can act in the following round.",
    "Battlemage": "Gain +1 initiative while attempting to channel in combat, and Advantage on opposed dispelling or magic-resistance throws.",
}

MATERIALS = {
    "Weapon": "Weapon allowance of 60 GP. Repeated weapon rewards combine.",
    "Armor": "Armor allowance of 60 GP. Repeated armor rewards combine.",
    "Endurance": "Increase Endurance by 1.",
    "Retainer": "Retainer with relevant skill 1, morale +2, and normal wage.",
    "Hound": "Choose a war dog or hunting dog.",
    "Mount": "Mount allowance of 60 GP. Results combine.",
    "Steed": "Steed allowance of 150 GP. Results combine.",
    "Ally": "Gain an important relationship.",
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
                lines.append(f"{item.amount:+d} retirement benefit.")
            case "asset":
                lines.append(f"Gain {item.amount} × {item.key}.")
            case "gold":
                lines.append(f"Gain 1d6 × {item.amount} GP.")
            case "allies":
                lines.append("Gain 1d3 + 1 allies.")
            case "skill_minimum":
                lines.append(f"Gain {item.key} 1 if your current level is lower.")
            case "benefit_bonus":
                lines.append(f"Gain +1 on {item.amount} separate future benefit roll(s).")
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


def success_chance(dm, target, *, natural=True):
    def success(raw):
        return (raw == 12) if natural and raw in (2, 12) else raw + dm >= target
    return sum(success(a + b) for a in range(1, 7) for b in range(1, 7)) / 36


def roll_step(state):
    if not state.queue or state.pending:
        return None
    item = state.queue[0]
    if item.op == "check":
        lines = describe([item])
        if item.key in rules.STATS:
            dm = rules.modifier(state.characteristics[item.key])
            basis = f"{STAT_NAMES[item.key]} DM"
        else:
            dm = state.skills.get(item.key, 0)
            basis = "skill level only"
        chance = success_chance(dm, item.target)
        return f"Roll {item.key} check", f"Roll 2d6 with {dm:+d} ({basis}). Success chance {chance:.1%}. {lines[0]}"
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
        dm = state.skills.get("Carousing", 0)
        chance = success_chance(dm, 8)
        return "Roll Carousing wager", f"Roll 2d6 with {dm:+d} Carousing. Success chance {chance:.1%}. Your stake is {item.amount} benefit(s)."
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
                effects=describe(row.effects))


def scene_view(state):
    scene = state.scene
    if not scene:
        return None
    entries = state.log[scene.first_entry - 1:]
    scenes = [dict(entry_id=entry.id, **details) for entry in entries
              if (details := narrative(entry, state))]
    return dict(
        kind=scene.kind, first_entry=scene.first_entry, events=scenes,
        step=roll_step(state), choices={
            label: stat_preview(state.characteristics, effects)
            for label, effects in state.pending.options.items()
        } if state.pending else {},
        choice_text={label: describe(effects) for label, effects in state.pending.options.items()} if state.pending else {},
        changes=[
            change(key, before, state.characteristics[key])
            for key, before in scene.before_stats.items() if state.characteristics[key] != before
        ],
    )


def catalog():
    return dict(
        stats=STAT_NAMES, backgrounds=rules.RULES.backgrounds, background_text=BACKGROUNDS,
        skills=SKILLS, traits=rules.RULES.traits, trait_text=TRAITS, materials=MATERIALS,
        careers=[career.model_dump() for career in rules.HUMAN_RULES.careers],
    )
