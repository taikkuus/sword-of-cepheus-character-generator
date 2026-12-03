"""Character-generation outcomes from core pp. 181–192."""
import json

from app.engine import soc2 as rules

ROWS = json.loads((rules.DATA / "species-mishaps.json").read_bytes())
LABELS = {"mishap": "Sorcery Mishap", "mutation": "Mutation", "corruption_weakness": "Corruption Weakness"}


def dice(state, die, label, count=1, sides=6):
    return rules.roll(state, die, label, count=count, sides=sides)[0]


def magical_note(state, text):
    rules.asset(state, f"Referee review: {text}")


def add_years(state, years):
    state.age += years
    state.term_age_advance += years


def stat_deltas(state, deltas):
    changes = {}
    for stat, amount in deltas.items():
        before = state.characteristics[stat]
        state.characteristics[stat] = max(1, before + amount)
        changes[stat] = state.characteristics[stat] - before
        rules.entry(state, f"{stat} is now {state.characteristics[stat]}.")
    return changes


def three_stats(state, die):
    candidates = list(rules.STATS)
    return [candidates.pop(dice(state, die, "Random characteristic", sides=size) - 1) for size in (6, 5, 4)]


def resolve(state, item, die):
    if item.op == "mutation_result":
        changes = state.mutations.pop(item.key)
        stat_deltas(state, {stat: -amount for stat, amount in changes.items()})
        state.assets = [asset for asset in state.assets if str(asset.id) != item.key]
        rules.entry(state, "Removed the selected mutation.")
        return
    if item.op == "mishap_result":
        if item.key == "explosion" or item.key == "blackened soul":
            count = 4 if item.key == "explosion" else 5
            damage = dice(state, die, "Magical damage", count)
            magical_note(state, f"Resolve {damage} damage from {item.key} under the combat and healing rules")
        return

    kind = item.op
    label = LABELS[kind]
    row = 10 * dice(state, die, f"{label} tens") + dice(state, die, f"{label} units")
    rules.entry(state, f"{label} {row}.")
    if (kind == "mishap" and 21 <= row <= 26) or (kind == "corruption_weakness" and 11 <= row <= 16):
        rules.enqueue(state, rules.effect("mutation"))
    elif kind == "mutation":
        mutation(state, row, die)
    elif kind == "corruption_weakness":
        weakness(state, row, die)
    else:
        mishap(state, row, die)


def mishap(state, row, die):
    description = ROWS["mishap"][str(row)]
    if row in {33, 66}:
        key = "explosion" if row == 33 else "blackened soul"
        rules.enqueue(state, rules.effect("check", key="END", target=8 if row == 33 else 6, passed=[],
                                         failed=[rules.effect("mishap_result", key=key)]))
    details = {}
    if "{n}" in description:
        count = {41: 2, 61: 2, 65: 3}.get(row, 1)
        details["n"] = dice(state, die, "Mishap consequence", count)
    if row == 15:
        details["ooze"] = ("gray oozes", "green slimes", "yellow molds")[(dice(state, die, "Ooze type") - 1) // 2]
    if row == 32:
        if state.spell_allowance:
            state.forgotten_spells += 1
        else:
            description = "Your aura ruptures. There is no known spell to lose."
    if row in {34, 43, 64}:
        stat_deltas(state, {{34: "INT", 43: "END", 64: "DEX"}[row]: -details["n"]})
    if row == 41:
        threshold = max(1, state.characteristics["END"])
        before = state.corruption // threshold
        state.corruption += details["n"]
        rules.enqueue(state, *[rules.effect("corruption_weakness")
                               for _ in range(state.corruption // threshold - before)])
    if row == 51:
        stat_deltas(state, {key: -dice(state, die, f"{key} curse loss") for key in three_stats(state, die)})
    if row == 54:
        face = dice(state, die, "Magical injury")
        if face <= 2:
            rules.asset(state, "Finger lost", dice(state, die, "Fingers lost", sides=3))
        elif face <= 4:
            rules.asset(state, "Teeth lost", message="Lost half your teeth.")
        elif face == 5:
            magical_note(state, "Crippled leg halves movement")
        else:
            rules.asset(state, "Eye lost")
    if row == 61:
        add_years(state, details["n"])
    magical_note(state, f"Sorcery Mishap {row}. " + description.format(**details))


def mutation(state, row, die):
    if row == 64 and state.species == "insectoid":
        rules.enqueue(state, rules.effect("mutation"))
        return
    if row == 66:
        if not state.mutations:
            rules.enqueue(state, rules.effect("mutation"))
            return
        options = {f"{item.label} (#{item.id})": [rules.effect("mutation_result", key=str(item.id))]
                   for item in state.assets if str(item.id) in state.mutations}
        rules.pause(state, "Choose a mutation to remove.", options)
        return
    description = ROWS["mutation"][str(row)]
    deltas, details = {}, {}
    if row == 11:
        details["size"] = "15 cm tall" if dice(state, die, "Change in size") <= 3 else "twice the original size"
        magical_note(state, "Track temporary DEX 1 and its weekly recovery")
    elif row == 13:
        details["limb"] = ("another leg. Movement increases by 5 m per action and DEX checks take −1"
                           if dice(state, die, "Additional limb") <= 2 else
                           "another arm, which can hold an item or shield, without granting extra attacks")
    elif row == 15:
        deltas = {"DEX": -3}
    elif row == 21:
        deltas = {"END": -(state.characteristics["END"] // 2)}
    elif row == 31:
        deltas = {stat: -dice(state, die, f"{stat} mutation loss") for stat in rules.PHYSICAL}
    elif row == 51:
        deltas = {"STR": -3, "END": -3}
    elif row in {23, 53, 54}:
        details["n"] = dice(state, die, "Mutation consequence", 2 if row == 53 else 1)
        if row == 53:
            add_years(state, details["n"])
    elif row == 55:
        deltas = {"SOC": -1}
    elif row == 61:
        increased = three_stats(state, die)
        deltas = {stat: 2 if stat in increased else -2 for stat in rules.STATS}
    elif row == 65:
        deltas = {"SOC": 1 - state.characteristics["SOC"]}
    changes = stat_deltas(state, deltas)
    magical_note(state, f"Mutation {row}. " + description.format(**details))
    state.mutations[str(state.assets[-1].id)] = changes


def weakness(state, row, die):
    stats = {25: "EDU", 26: "SOC", 32: "DEX", 34: "INT", 36: "END", 44: "STR"}
    if row in stats:
        stat_deltas(state, {stats[row]: -2})
    years = dice(state, die, "Corruption aging") if row == 53 else 0
    if years:
        add_years(state, years)
    magical_note(state, f"Corruption Weakness {row}. " + ROWS["corruption_weakness"][str(row)].format(n=years))
