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
    "Athletics": "Climb, swim, run, and perform feats of physical exertion.",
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
    "Awareness": "Helps you notice threats and details that might otherwise escape attention.",
    "Armor Piercing": "Your melee technique can overcome some of an opponent’s armor protection.",
    "Backstab": "Exploit an opening against an opponent who is unaware of your attack.",
    "Blind Fighting": "Fight effectively when darkness or poor visibility obscures your opponent.",
    "Beast Friendship": "Gain an advantage when befriending or calming animals.",
    "Berserker": "Enter a fighting frenzy for its benefits and drawbacks.",
    "Combat Healer": "Use your healing training to tend casualties during combat.",
    "Battlemage": "Use your sorcery training for spellcasting in battle.",
}

NARRATIVES = {
    "Barbarian": (
        "Hard travel and violence catch up with you. Find out what lasting mark they leave.",
        "Time in a city gives you the chance to learn from its people or its trades.",
        "You spot signs that someone is spying. A quick mind could turn that discovery into useful experience.",
        "A punishing stretch tests your endurance. You may come away more resourceful, or injured.",
        "You escape captivity, but the ordeal costs you part of what you would take from the career.",
        "Something outside your usual duties changes your story. Choose where it happened.",
        "You bring somebody out of danger. They remember what you did for them.",
        "Your route takes you beyond familiar country, where you can learn from the journey.",
        "You take a serious risk to help others. Your deed earns a benefit, regardless of how the attempt ends.",
        "You find something valuable enough to improve your prospects at retirement.",
        "A patron takes an interest in you and raises your standing.",
    ),
    "Hinterlands": (
        "A wild threat forces you to defend yourself. The encounter teaches a lesson in survival.",
        "You leave the wilds with less reward than you expected.",
        "A relationship turns against you.",
        "An encounter leaves you choosing between a costly friend and a profitable feud.",
        "The road brings you into a city, and its own troubles.",
        "Someone in the hinterlands makes common cause with you.",
        "Travel among unfamiliar people gives you a chance to learn their language.",
        "Time spent learning in the wild adds to your education.",
        "You come across a modest fortune away from settled lands.",
        "Your efforts earn an unexpected reward.",
        "Something out of the ordinary interrupts your journey.",
    ),
    "Village": (
        "An incident in the village leaves you at risk of a lasting wound.",
        "A costly lesson gives you practical experience with weapons.",
        "Someone in the village takes offense and becomes an enemy.",
        "A village dispute leaves you with a friend on one side and an enemy on the other.",
        "Local people offer you a chance to learn how they speak or how their community works.",
        "A villager comes to trust you and becomes an ally.",
        "The village recognizes your contribution, improving your standing.",
        "The people you helped find a way to reward you.",
        "Village life brings an unexpected sum of gold.",
        "A loss forces you to give up a benefit or a relationship.",
        "Your visit takes an unusual turn.",
    ),
    "City": (
        "The city proves dangerous, and you may carry a lasting injury away from it.",
        "An old friendship turns sour in the crowded streets.",
        "Illness strikes. A healing check determines whether you face lasting consequences.",
        "An urban hazard leaves you choosing the best way through under pressure.",
        "Trouble drives you out of your career and costs you your accumulated benefits.",
        "You find somebody willing to stand by you in the city.",
        "City life puts you in contact with speakers of another language.",
        "An opportunity in the city pays out a modest sum of gold.",
        "Your city dealings earn an unexpected reward.",
        "An encounter at court gives you a chance to earn a powerful ally.",
        "Even by city standards, what happens next is unusual.",
    ),
    "Unusual": (
        "An unexpected teacher offers instruction in a magical discipline.",
        "A land grant comes with a dispute and a powerful enemy.",
        "A reversal wipes out the benefits you have accumulated.",
        "Extreme danger threatens two injuries if your endurance fails you.",
        "An encounter leaves somebody with a lasting grievance.",
        "An unusual meeting brings several people into your circle.",
        "A familiar enters your story. Work out its details with the referee.",
        "You acquire a magic item whose details belong to the campaign.",
        "An extraordinary discovery brings a sizeable sum of gold.",
        "A gap in your memory leaves a mystery for the campaign.",
        "A religious encounter deepens your knowledge and raises your standing.",
    ),
}

MATERIALS = {
    "Weapon": "Weapon allowance of 60 GP. Repeated weapon rewards combine.",
    "Armor": "Armor allowance of 60 GP. Repeated armor rewards combine.",
    "Endurance": "Increase Endurance by 1.",
    "Retainer": "Retainer with relevant skill 1, morale +2, and normal wage.",
    "Hound": "Choose a war dog or hunting dog.",
    "Mount": "Mount worth up to 60 GP.",
}


def describe(effects):
    """Show mechanical stakes using the same effects that drive resolution."""
    lines = []
    for item in effects:
        match item.op:
            case "choice":
                lines.append(item.prompt + " Options: " + ", ".join(item.options) + ".")
            case "check":
                passed = " ".join(describe(item.passed)) or "No further effect."
                failed = " ".join(describe(item.failed)) or "No further effect."
                lines.append(f"{item.key} 8+ check. Pass: {passed} Fail: {failed}")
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
        return f"Roll {item.key} check", f"Roll 2d6 with {dm:+d} ({basis}). {lines[0]}"
    if item.op == "table":
        return f"Roll {item.key} event", f"Roll 2d6 on the {item.key} event table to see what happens."
    if item.op == "aging_roll":
        return "Roll aging", (
            f"Roll 2d6 − {len(state.terms)} completed terms. A result of 1 or higher has no effect. "
            "A result of 0 or lower reduces characteristics and may trigger an aging crisis."
        )
    if item.op == "injury":
        dm = rules.modifier(state.characteristics["END"])
        martial = int(state.career_rules.martial)
        return "Roll injury check", (
            f"Roll 2d6 with {dm:+d} Endurance DM and {(-martial):+d} career DM against 8. "
            "The margin determines characteristic loss, a lasting injury, scars, or no lasting effect."
        )
    if item.op == "injury_detail":
        return "Roll injury detail", "Roll 1d6 to identify the lasting injury."
    if item.op == "crisis":
        return "Roll aging crisis", "Roll an unmodified 2d6 against 6. Survival restores depleted characteristics to 1 and forces retirement. Failure ends the character’s life."
    if item.op == "gold":
        return "Roll treasure", f"Roll 1d6 and multiply it by {item.amount} to find the amount of gold."
    if item.op == "allies":
        return "Roll for allies", "Roll 1d3 and add 1 to find how many allies you gain."
    return None


def stat_preview(characteristics, effects):
    return [
        change(item.key, characteristics[item.key], max(0, characteristics[item.key] - item.amount))
        for item in effects if item.op == "aging_reduce"
    ]


def change(key, before, after):
    return dict(key=key, before=before, after=after,
                before_dm=rules.modifier(before), after_dm=rules.modifier(after))


def narrative(entry):
    if not entry.dice or not entry.text.endswith(" table"):
        return None
    table = entry.text.removesuffix(" table")
    if table not in NARRATIVES or entry.total not in rules.RULES.tables[table]:
        return None
    row = rules.RULES.tables[table][entry.total]
    return dict(table=table, title=row.title, description=NARRATIVES[table][entry.total - 2],
                effects=describe(row.effects))


def scene_view(state):
    scene = state.scene
    if not scene:
        return None
    entries = state.log[scene.first_entry - 1:]
    scenes = [dict(entry_id=entry.id, **details) for entry in entries
              if (details := narrative(entry))]
    return dict(
        kind=scene.kind, first_entry=scene.first_entry, events=scenes,
        step=roll_step(state), choices={
            label: stat_preview(state.characteristics, effects)
            for label, effects in state.pending.options.items()
        } if state.pending else {},
        changes=[
            change(key, before, state.characteristics[key])
            for key, before in scene.before_stats.items() if state.characteristics[key] != before
        ],
    )


def catalog():
    return dict(
        stats=STAT_NAMES, backgrounds=rules.RULES.backgrounds, background_text=BACKGROUNDS,
        skills=SKILLS, traits=rules.RULES.traits, trait_text=TRAITS, materials=MATERIALS,
        careers=[career.model_dump() for career in rules.CAREERS.values()],
    )
