"""Human fantasy lifepath. Printed references are listed with the rule data."""
from collections.abc import Callable
from itertools import combinations
from pathlib import Path
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, TypeAdapter, model_validator

STATS = ("STR", "DEX", "END", "INT", "EDU", "SOC")
PHYSICAL, MENTAL = STATS[:3], STATS[3:]
ARRAY = [5, 6, 7, 8, 9, 10]
PICKS = (2, 2, 2, 1, 1, 1, 1)
TRAITS = (1, 1, 2, 2, 3, 3, 4)
MAX_TERMS = len(PICKS)
Die = Callable[[int], int]


class Model(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class KeyEffect(Model):
    op: Literal["skill", "table"]
    key: str


class AmountEffect(Model):
    op: Literal["benefit", "gold", "injury_detail"]
    amount: int


class TargetEffect(Model):
    op: Literal["stat", "asset", "aging_reduce", "injury_reduce"]
    key: str
    amount: int


class SimpleEffect(Model):
    op: Literal["injury", "lose_benefits", "betray", "lose_ally", "retire", "allies", "crisis", "aging_roll"]


class CheckEffect(Model):
    op: Literal["check"]
    key: str
    passed: list["Effect"]
    failed: list["Effect"]


class ChoiceEffect(Model):
    op: Literal["choice"]
    prompt: str
    options: dict[str, list["Effect"]]


Effect = Annotated[
    KeyEffect | AmountEffect | TargetEffect | SimpleEffect | CheckEffect | ChoiceEffect,
    Field(discriminator="op"),
]
CheckEffect.model_rebuild()
ChoiceEffect.model_rebuild()


class Row(Model):
    title: str
    effects: list[Effect]


class Career(Model):
    id: str
    name: str
    martial: bool
    event_table: str
    prerequisites: dict[str, int] = Field(default_factory=dict)
    service: list[str]
    specialist: list[str]
    advanced: list[str]
    gold: list[int] = Field(min_length=6, max_length=6)
    materials: list[str] = Field(min_length=6, max_length=6)
    package_items: list[str]
    package_gold: int


class Rules(Model):
    source: str
    pages: dict[str, str]
    backgrounds: dict[str, list[str]]
    careers: list[Career]
    traits: dict[str, tuple[str, int]]
    tables: dict[str, dict[int, Row]]

    @model_validator(mode="after")
    def check_tables(self):
        def check_effects(effects):
            for effect in effects:
                if effect.op == "table" and effect.key not in self.tables:
                    raise ValueError(f"Unknown table: {effect.key}")
                if effect.op == "choice":
                    for branch in effect.options.values():
                        check_effects(branch)
                if effect.op == "check":
                    check_effects(effect.passed)
                    check_effects(effect.failed)

        ids = {career.id for career in self.careers}
        names = {career.name for career in self.careers}
        if not ids or len(ids) != len(self.careers) or len(names) != len(self.careers):
            raise ValueError("Career IDs and names must be unique.")
        for career in self.careers:
            if career.event_table not in self.tables or set(career.prerequisites) - set(STATS):
                raise ValueError(f"Invalid career rules: {career.id}")
        for table, rows in self.tables.items():
            if set(rows) != set(range(2, 13)) or table not in self.pages:
                raise ValueError(f"Incomplete or uncited table: {table}")
            for row in rows.values():
                check_effects(row.effects)
        return self


RULES = Rules.model_validate_json(
    (Path(__file__).parents[1] / "data/soc2/barbarian.json").read_bytes()
)
CAREERS = {career.id: career for career in RULES.careers}
SKILLS = sorted({
    *(skill for career in RULES.careers for skill in career.service + career.specialist + career.advanced),
    *(skill for group in RULES.backgrounds.values() for skill in group),
    "Deception", "Alchemy", "Artifice", "Sorcery",
})


MAGIC = {"Alchemy", "Artifice", "Sorcery"}



class Options(Model):
    generation: Literal["fixed", "rolled"] = "fixed"
    cap_three: bool = False


class Entry(Model):
    id: int
    term: int
    text: str
    dice: list[int] = Field(default_factory=list)
    modifier: int = 0
    total: int | None = None
    target: int | None = None
    success: bool | None = None


class AssetNote(Model):
    name: str = ""
    description: str = ""


class Asset(Model):
    id: int
    label: str
    count: int = 1
    term: int
    notes: dict[str, AssetNote] = Field(default_factory=dict)


class Ledger(Model):
    term: int
    reason: str
    delta: int


class Term(Model):
    number: int
    start_age: int
    end_age: int


class Pending(Model):
    id: int
    prompt: str
    options: dict[str, list[Effect]]


class Scene(Model):
    kind: Literal["event", "aging", "benefit"]
    first_entry: int
    before_stats: dict[str, int] = Field(default_factory=dict)


class State(Model):
    name: str = Field(min_length=1, max_length=100)
    options: Options
    phase: Literal[
        "generate", "assign", "background", "career", "service", "train",
        "event", "resolve", "continue", "benefits", "traits", "done", "dead",
    ] = "generate"
    scores: list[int] = Field(default_factory=list)
    characteristics: dict[str, int] = Field(default_factory=dict)
    skills: dict[str, int] = Field(default_factory=dict)
    background: str | None = None
    career: str | None = None
    age: int = 14
    terms: list[Term] = Field(default_factory=list)
    picks: int = 0
    stat_bought: bool = False
    event_stage: Literal["event", "aging", "benefit"] | None = None
    queue: list[Effect] = Field(default_factory=list)
    pending: Pending | None = None
    scene: Scene | None = None
    forced: bool = False
    ledger: list[Ledger] = Field(default_factory=list)
    exchanged: list[str] = Field(default_factory=list)
    package: bool = False
    gold: int = 0
    assets: list[Asset] = Field(default_factory=list)
    traits: list[str] = Field(default_factory=list)
    log: list[Entry] = Field(default_factory=list)

    @property
    def career_rules(self) -> Career:
        return CAREERS[self.career]

    @property
    def balance(self):
        return sum(entry.delta for entry in self.ledger)

    @property
    def term_number(self):
        active = (self.event_stage == "event" or (self.event_stage is None
                  and self.phase in {"service", "train", "event"}))
        return len(self.terms) + active

    @property
    def stamina(self):
        return self.characteristics.get("END", 0) + self.skills.get("Athletics", 0)

    @property
    def skill_total(self):
        return sum(self.skills.values())

    @property
    def skill_budget(self):
        return sum(self.characteristics.get(key, 0) for key in ("INT", "EDU"))


class Action(Model):
    kind: Literal[
        "roll_stats", "assign", "background", "enter", "service", "train",
        "raise_stat", "event", "resolve", "continue", "retire", "gold",
        "material", "exchange", "package", "reduce", "trait", "finalize",
        "roll_step", "acknowledge", "rename", "annotate",
    ]
    value: str | None = Field(default=None, max_length=200)
    scores: list[int] | None = Field(default=None, max_length=6)
    choice_id: int | None = None
    asset_id: int | None = Field(default=None, ge=1)
    slot: int | None = Field(default=None, ge=1)
    description: str | None = Field(default=None, max_length=500)


def modifier(score: int) -> int:
    return score // 3 - 2


def begin(name: str, options: Options) -> State:
    state = State(name=name, options=options)
    if options.generation == "fixed":
        state.scores = ARRAY.copy()
        state.phase = "assign"
    return state


def cap(state: State):
    if state.term_number == 1 and state.phase in {"service", "train", "event", "resolve"} and state.event_stage != "benefit":
        return 2
    return 3 if state.options.cap_three else float("inf")


def selections(state: State) -> dict[str, list[str]]:
    """The legal actions and their selectable values, shared by API and UI."""
    phase = state.phase
    if state.scene:
        if state.pending:
            return {"resolve": list(state.pending.options)}
        return {"roll_step": []} if state.queue else {"acknowledge": []}
    if phase in {"dead", "done"}:
        return {}
    if phase == "generate":
        return {"roll_stats": []}
    if phase == "assign":
        return {"assign": []}
    if phase == "background":
        return {"background": [f"{name}: {skill}" for name, skills in RULES.backgrounds.items()
                               for skill in skills]}
    if phase == "career":
        eligible = [career.name for career in CAREERS.values()
                    if all(state.characteristics[key] >= score
                           for key, score in career.prerequisites.items())]
        return {"enter": eligible} if eligible else {}
    if phase == "service":
        return {"service": [key for key in state.career_rules.service if state.skills[key] < 1]}
    if phase == "train":
        skills = state.career_rules.service + state.career_rules.specialist
        if state.characteristics["EDU"] >= 8:
            skills += state.career_rules.advanced
        actions = {"train": [key for key in dict.fromkeys(skills) if state.skills.get(key, 0) < cap(state)]}
        if not state.stat_bought:
            actions["raise_stat"] = list(STATS)
        return actions
    if phase == "event":
        return {"event": []}
    if phase == "resolve":
        return {"resolve": list(state.pending.options)}
    if phase == "continue":
        actions = {"retire": []}
        if not state.forced and len(state.terms) < MAX_TERMS:
            actions["continue"] = []
        return actions
    if phase == "benefits":
        skills = [key for key in SKILLS if key not in state.exchanged
                  and state.skills.get(key, 0) < cap(state)
                  and (key not in MAGIC or key in state.skills)]
        actions = {"gold": [], "material": []}
        if skills:
            actions["exchange"] = skills
        if not state.package:
            actions["package"] = []
        return actions
    if state.skill_total > state.skill_budget:
        return {"reduce": [key for key, level in state.skills.items() if level > 0]}
    actions = {}
    allowance = TRAITS[len(state.terms) - 1]
    if len(state.traits) < allowance:
        choices = [trait for trait, (key, score) in RULES.traits.items()
                   if trait not in state.traits
                   and (state.characteristics if key in STATS else state.skills).get(key, 0) >= score]
        if choices:
            actions["trait"] = choices
    if len(state.traits) == allowance or not actions:
        actions["finalize"] = []
    return actions


def entry(state: State, text: str, **roll_fields):
    state.log.append(Entry(id=len(state.log) + 1, term=state.term_number, text=text, **roll_fields))


def roll(state: State, die: Die, text: str, count=2, sides=6, dm=0, target=None, natural=False):
    faces = [die(sides) for _ in range(count)]
    if any(type(face) is not int or not 1 <= face <= sides for face in faces):
        raise ValueError("Die source returned an invalid face.")
    raw = sum(faces)
    total = raw + dm
    success = None if target is None else total >= target
    if natural and raw in (2, 12):
        success = raw == 12
    entry(state, text, dice=faces, modifier=dm, total=total, target=target, success=success)
    return total, success


def ledger(state: State, reason: str, delta: int):
    applied = max(-state.balance, delta)
    state.ledger.append(Ledger(term=state.term_number, reason=reason, delta=applied))
    entry(state, f"{reason}: {applied:+d} benefit(s).")


def asset(state: State, label: str, count=1, *, message=None):
    entry(state, message or (f"Gained {label}." if count == 1 else f"Gained {count} × {label}."))
    state.assets.append(Asset(id=state.log[-1].id, label=label, count=count, term=state.term_number))


def pause(state: State, prompt: str, options: dict):
    entry(state, prompt)
    state.phase = "resolve"
    state.pending = Pending.model_validate(dict(id=state.log[-1].id, prompt=prompt, options=options))


def enqueue(state: State, *effects):
    state.queue[:0] = effects


def effect(op, **fields):
    return EFFECT_ADAPTER.validate_python(dict(op=op, **fields))


EFFECT_ADAPTER = TypeAdapter(Effect)


def table_roll(state: State, name: str, die: Die):
    total, _ = roll(state, die, f"{name} table")
    row = RULES.tables[name][total]
    entry(state, row.title)
    enqueue(state, *row.effects)


def skill_gain(state: State, key: str):
    state.skills[key] = state.skills.get(key, 0) + 1
    entry(state, f"{key} increased to {state.skills[key]}.")


def event_skill(state: State, key: str):
    if state.skills.get(key, 0) < cap(state):
        skill_gain(state, key)
        return
    options = {skill: [effect("skill", key=skill)] for skill in SKILLS
               if skill not in MAGIC
               and state.skills.get(skill, 0) < cap(state)}
    if options:
        pause(state, f"{key} is capped. Choose another skill to improve.", options)
    else:
        asset(state, f"Referee review: capped {key} reward")


def relationship(state: State, replacing: bool):
    allies = [item for item in state.assets if item.label in {"Ally", "Royal ally"}]
    if allies:
        item = allies[-1]
        entry(state, f"Lost {item.label.lower()} (relationship #{item.id}).")
        item.notes.pop(str(item.count), None)
        item.count -= 1
        if not item.count:
            state.assets.remove(item)
    if replacing:
        asset(state, "Enemy")


ROLL_EFFECTS = {"table", "check", "gold", "allies", "injury", "injury_detail", "crisis", "aging_roll"}


def resolve_effects(state: State, die: Die, *, trigger_roll=False):
    while state.queue and state.pending is None:
        item = state.queue[0]
        op = item.op
        if op == "crisis" and all(state.characteristics.values()):
            state.queue.pop(0)
            continue
        if state.scene and op in ROLL_EFFECTS:
            if not trigger_roll:
                return
            trigger_roll = False
        state.queue.pop(0)
        if op == "table":
            table_roll(state, item.key, die)
        elif op == "choice":
            options = dict(item.options)
            if "Lose an ally" in options:
                if not any(a.label in {"Ally", "Royal ally"} for a in state.assets):
                    del options["Lose an ally"]
                elif not state.balance:
                    del options["Lose a benefit"]
            pause(state, item.prompt, options)
        elif op == "check":
            dm = (modifier(state.characteristics[item.key]) if item.key in STATS
                  else state.skills.get(item.key, 0))
            _, success = roll(state, die, f"{item.key} check", dm=dm, target=8, natural=True)
            enqueue(state, *(item.passed if success else item.failed))
        elif op == "skill":
            event_skill(state, item.key)
        elif op == "stat":
            state.characteristics[item.key] = max(1, state.characteristics[item.key] + item.amount)
            entry(state, f"{item.key} is now {state.characteristics[item.key]}.")
        elif op == "benefit":
            ledger(state, "Event adjustment", item.amount)
        elif op == "lose_benefits":
            ledger(state, "All accrued benefits lost", -state.balance)
        elif op == "asset":
            asset(state, item.key, item.amount)
        elif op in {"betray", "lose_ally"}:
            relationship(state, replacing=op == "betray")
        elif op == "gold":
            value, _ = roll(state, die, "Treasure multiplier", count=1)
            state.gold += value * item.amount
            entry(state, f"Gained {value * item.amount} GP.")
        elif op == "allies":
            value, _ = roll(state, die, "Number of allies", count=1, sides=3, dm=1)
            asset(state, "Ally", value)
        elif op == "retire":
            state.forced = True
            entry(state, "The event forces retirement after completing this term.")
        elif op == "injury":
            injury(state, die)
        elif op == "injury_detail":
            injury_detail(state, die, item.amount)
        elif op == "aging_roll":
            result, _ = roll(state, die, "Aging", dm=-len(state.terms))
            if result >= 1:
                entry(state, "Aging has no effect this term.")
            aging(state, result)
        elif op == "injury_reduce":
            state.characteristics[item.key] = max(1, state.characteristics[item.key] - item.amount)
            entry(state, f"Injury reduced {item.key} to {state.characteristics[item.key]}.")
        elif op == "aging_reduce":
            state.characteristics[item.key] = max(0, state.characteristics[item.key] - item.amount)
            entry(state, f"Aging reduced {item.key} to {state.characteristics[item.key]}.")
        elif op == "crisis":
            crisis(state, die)
        else:
            raise ValueError(f"Unsupported effect: {op}")


def injury(state: State, die: Die):
    total, _ = roll(state, die, "Injury check", dm=modifier(state.characteristics["END"])
                    - int(state.career_rules.martial), target=8)
    result = total - 8
    if result <= -6 or result == 0:
        if state.scene:
            enqueue(state, effect("injury_detail", amount=result))
        else:
            injury_detail(state, die, result)
    elif result <= -2:
        enqueue(state, *(effect("injury_reduce", key=key, amount=1) for key in PHYSICAL))
        asset(state, "Physical injury")
    elif result == -1:
        pause(state, "Choose a physical characteristic to lose 2 points (minimum 1).",
              {key: [effect("injury_reduce", key=key, amount=2)] for key in PHYSICAL})
        asset(state, "Physical injury")
    elif result < 6:
        asset(state, "Visible scars")
    else:
        entry(state, "The injury leaves no lasting effects.")


def injury_detail(state: State, die: Die, result: int):
    face, _ = roll(state, die, "Permanent injury detail", count=1)
    labels = (("Hand lost", "Eye lost", "Foot lost") if result <= -6
              else ("Severe scars", "Finger lost", "Teeth lost"))
    asset(state, labels[(face - 1) // 2])


def open_scene(state: State, kind: Literal["event", "aging", "benefit"]):
    state.event_stage = kind
    state.scene = Scene(kind=kind, first_entry=len(state.log) + 1,
                        before_stats=state.characteristics.copy())
    state.phase = "resolve"


def finish_term(state: State):
    number = state.term_number
    state.event_stage = "aging"
    state.terms.append(Term(number=number, start_age=state.age, end_age=state.age + 4))
    state.age += 4
    entry(state, f"Term {number} completed at age {state.age}.")
    return number


def acknowledge(state: State):
    kind = state.scene.kind
    state.scene = None
    if kind == "event" and finish_term(state) >= 4:
        open_scene(state, "aging")
        enqueue(state, effect("aging_roll"))
        return
    state.event_stage = None
    if state.phase == "dead":
        return
    if kind == "benefit":
        state.phase = "benefits" if state.balance else "traits"
    else:
        state.phase = "continue"


def aging(state: State, result: int):
    if result >= 1:
        return
    base = 0 if result >= -1 else 1 if result >= -4 else 2
    extra = {0: 1, -1: 2, -3: 1, -4: 2}.get(result, 0)
    groups = list(combinations(PHYSICAL, extra))
    mental = MENTAL if result <= -6 else (None,)
    options = {}
    for group in groups:
        for mind in mental:
            reductions = {key: base + (key in group) for key in PHYSICAL}
            if mind:
                reductions[mind] = 1
            options[", ".join(f"{key} −{n}" for key, n in reductions.items() if n)] = [
                effect("aging_reduce", key=key, amount=n) for key, n in reductions.items() if n
            ]
    enqueue(state, effect("crisis"))
    if len(options) == 1:
        enqueue(state, *next(iter(options.values())))
    else:
        pause(state, "Choose which characteristics are affected by aging.", options)


def crisis(state: State, die: Die):
    depleted = [key for key in STATS if state.characteristics[key] == 0]
    if not depleted:
        return
    _, survived = roll(state, die, "Aging crisis survival", target=6)
    state.forced = True
    if survived:
        for key in depleted:
            state.characteristics[key] = 1
        entry(state, "Survived the aging crisis. Retirement is mandatory.")
    else:
        state.phase = "dead"
        entry(state, "The character died during the aging crisis.")


def settle(state: State, die: Die):
    resolve_effects(state, die)
    if state.scene or state.pending:
        return
    if state.event_stage == "event":
        number = finish_term(state)
        if number >= 4:
            result, _ = roll(state, die, "Aging", dm=-number)
            aging(state, result)
        resolve_effects(state, die)
        if state.pending:
            return
    if state.phase != "dead":
        if state.event_stage == "benefit":
            state.phase = "benefits" if state.balance else "traits"
        else:
            state.phase = "continue"
            if state.forced:
                start_retirement(state)
    state.event_stage = None


def start_term(state: State):
    number = len(state.terms) + 1
    state.picks = PICKS[number - 1]
    state.stat_bought = False
    state.phase = "service" if number == 1 else "train"
    ledger(state, f"Term {number} benefit", 1)
    if number == 1:
        for key in state.career_rules.service:
            state.skills.setdefault(key, 0)


def start_retirement(state: State):
    state.phase = "benefits" if state.balance else "traits"
    entry(state, "Retired from the career.")


def spend(state: State, kind: str, value: str | None, die: Die):
    career = state.career_rules
    ledger(state, f"Spent on {kind}", -1)
    if kind == "gold":
        face, _ = roll(state, die, "Gold roll", count=1)
        state.gold += career.gold[face - 1]
        entry(state, f"Gained {career.gold[face - 1]} GP.")
    elif kind == "material":
        face, _ = roll(state, die, "Material roll", count=1)
        label = career.materials[face - 1]
        if label in {"Weapon", "Armor"}:
            budget = f"{label} budget (GP)"
            existing = next((item for item in state.assets if item.label == budget), None)
            if existing:
                existing.count += 60
                entry(state, f"{label} budget increased to {existing.count} GP.")
            else:
                message = f"Received a {label.lower()} allowance of 60 GP." if state.scene else None
                asset(state, budget, 60, message=message)
        elif label == "Endurance":
            state.characteristics["END"] += 1
            entry(state, "END increased by 1.")
        elif label == "Hound":
            state.event_stage = "benefit"
            pause(state, "Choose a hound.", {key: [effect("asset", key=key, amount=1)]
                                           for key in ("War dog", "Hunting dog")})
        else:
            details = {"Mount": "Mount (up to 60 GP)",
                       "Retainer": "Retainer (highest relevant skill 1, morale +2, normal wage)"}
            asset(state, details[label])
    elif kind == "exchange":
        state.exchanged.append(value)
        skill_gain(state, value)
    else:
        state.package = True
        for label in career.package_items:
            asset(state, label)
        state.gold += career.package_gold
        entry(state, f"Equipment package includes {career.package_gold} GP.")
    if state.scene is None and state.pending is None and state.balance == 0:
        state.phase = "traits"


def asset_category(item: Asset) -> str:
    label = item.label
    if label in {"Ally", "Royal ally", "Enemy", "Noble enemy", "SOC relationship allowance (contact)"}:
        return "Relationships"
    if label in {"Language", "Additional language"}:
        return "Languages"
    if label in {"Hand lost", "Eye lost", "Foot lost", "Severe scars", "Finger lost",
                 "Teeth lost", "Physical injury", "Visible scars"}:
        return "Injuries"
    if label.startswith("Referee review") or label == "Memory gap":
        return "Referee notes"
    return "Equipment and entitlements"


def update_details(state: State, action: Action):
    if action.choice_id is not None or action.scores is not None:
        raise ValueError("Unexpected choice or scores.")
    name = (action.value or "").strip()
    if len(name) > 100:
        raise ValueError("Enter a name of at most 100 characters.")
    if action.kind == "rename":
        if not name or action.asset_id is not None or action.slot is not None or action.description is not None:
            raise ValueError("Enter a character name.")
        state.name = name
        return
    item = next((item for item in state.assets if item.id == action.asset_id), None)
    if (item is None or asset_category(item) not in {"Relationships", "Languages"}
            or action.slot is None or action.slot > item.count):
        raise ValueError("Choose an existing relationship or language.")
    item.notes[str(action.slot)] = AssetNote(name=name, description=(action.description or "").strip())


def advance(state: State, action: Action, die: Die, *, interactive=False):
    """Apply one validated action. Callers commit only after success."""
    kind, value = action.kind, action.value
    if interactive and kind in {"rename", "annotate"}:
        update_details(state, action)
        return state
    if action.asset_id is not None or action.slot is not None or action.description is not None:
        raise ValueError("Asset details are only accepted when editing an asset.")
    allowed = selections(state)
    if kind not in allowed:
        raise ValueError("This action is unavailable in the current phase.")
    values = allowed[kind]
    if (values and value not in values) or (not values and value is not None):
        raise ValueError("Select one of the available options.")
    if kind != "assign" and action.scores is not None:
        raise ValueError("Scores are only accepted during assignment.")
    if kind != "resolve" and action.choice_id is not None:
        raise ValueError("Choice ID is only accepted when resolving a pending choice.")
    if kind == "roll_stats":
        state.scores = [roll(state, die, f"Characteristic roll {i}")[0] for i in range(1, 7)]
        state.phase = "assign"
    elif kind == "assign":
        if action.scores is None or sorted(action.scores) != sorted(state.scores):
            raise ValueError("Assign each generated score exactly once.")
        state.characteristics = dict(zip(STATS, action.scores))
        entry(state, "Assigned characteristics.")
        state.phase = "background"
    elif kind == "background":
        state.background, skill = value.split(": ", 1)
        entry(state, f"Background: {state.background}.")
        skill_gain(state, skill)
        state.phase = "career"
    elif kind == "enter":
        state.career = next(career.id for career in CAREERS.values() if career.name == value)
        ledger(state, "Initial career benefit", 1)
        start_term(state)
    elif kind == "service":
        skill_gain(state, value)
        state.phase = "train"
    elif kind in {"train", "raise_stat"}:
        if kind == "train":
            skill_gain(state, value)
        else:
            state.characteristics[value] += 1
            state.stat_bought = True
            entry(state, f"Training raised {value} to {state.characteristics[value]}.")
        state.picks -= 1
        if state.picks == 0:
            state.phase = "event"
    elif kind == "event":
        if interactive:
            open_scene(state, "event")
        else:
            state.event_stage = "event"
        table_roll(state, state.career_rules.event_table, die)
        settle(state, die)
    elif kind == "roll_step":
        resolve_effects(state, die, trigger_roll=True)
    elif kind == "acknowledge":
        acknowledge(state)
    elif kind == "resolve":
        if action.choice_id != state.pending.id:
            raise ValueError("This choice is stale.")
        enqueue(state, *state.pending.options[value])
        state.pending = None
        entry(state, f"Chose {value}.")
        settle(state, die)
    elif kind == "continue":
        start_term(state)
    elif kind == "retire":
        start_retirement(state)
    elif kind in {"gold", "material", "exchange", "package"}:
        if interactive:
            open_scene(state, "benefit")
        spend(state, kind, value, die)
    elif kind == "reduce":
        state.skills[value] -= 1
        entry(state, f"Reduced {value} to {state.skills[value]} for the final skill limit.")
    elif kind == "trait":
        state.traits.append(value)
        entry(state, f"Selected {value}.")
    elif kind == "finalize":
        missing = TRAITS[len(state.terms) - 1] - len(state.traits)
        if missing:
            asset(state, "Referee review: remaining trait selection", missing)
        for stat, label in (("EDU", "Additional language"), ("SOC", "SOC relationship allowance (contact)")):
            count = modifier(state.characteristics[stat])
            if count > 0:
                asset(state, label, count)
        state.phase = "done"
        entry(state, "Completed character creation.")
    return state
