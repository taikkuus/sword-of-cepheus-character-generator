"""Human fantasy lifepath. Printed references are listed with the rule data."""
from collections.abc import Callable
from itertools import combinations
import json
from pathlib import Path
from typing import Annotated, Literal

from app.engine import soc2_reference as reference

from pydantic import BaseModel, ConfigDict, Field, TypeAdapter, model_validator

STATS = ("STR", "DEX", "END", "INT", "EDU", "SOC")
PHYSICAL, MENTAL = STATS[:3], STATS[3:]
ARRAY = [5, 6, 7, 8, 9, 10]
PICKS = (2, 2, 2, 1, 1, 1, 1)
TRAITS = (1, 1, 2, 2, 3, 3, 4)
MAX_TERMS = len(PICKS)
Die = Callable[[int], int]
DataVersion = Literal["barbarian-1", "human-2", "human-3", "human-4", "human-5", "human-6", "species-1"]
LATEST_HUMAN_VERSION = "human-6"
SPECIES_VERSION = "species-1"
POINT_MIN, POINT_MAX, POINT_TOTAL = 2, 12, 42
JACK = "Jack o’ Trades"


class Model(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class KeyEffect(Model):
    op: Literal["skill", "table", "skill_minimum", "material", "referee", "mishap_result", "mutation_result"]
    key: str


class AmountEffect(Model):
    op: Literal["benefit", "gold", "injury_detail", "benefit_bonus", "wager_roll", "material_roll"]
    amount: int


class TargetEffect(Model):
    op: Literal["stat", "asset", "aging_reduce", "injury_reduce"]
    key: str
    amount: int


class SimpleEffect(Model):
    op: Literal["injury", "lose_benefits", "betray", "lose_ally", "retire", "allies", "crisis", "aging_roll", "wager", "worst_injury", "random_item", "familiar", "land", "spell_item", "spirit_spell", "best_injury", "event_training", "shed_tail", "mishap", "mutation", "corruption_weakness"]


class CheckEffect(Model):
    op: Literal["check"]
    key: str
    target: int = Field(default=8, ge=2)
    hazard: Literal["disease", "fire"] | None = None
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
    description: str = ""
    effects: list[Effect]


class Career(Model):
    id: str
    name: str
    martial: bool
    event_table: str
    prerequisites: dict[str, int] = Field(default_factory=dict)
    service: list[str] = Field(min_length=6, max_length=6)
    specialist: list[str] = Field(min_length=6, max_length=6)
    advanced: list[str] = Field(min_length=6, max_length=6)
    gold: list[int] = Field(min_length=6, max_length=6)
    materials: list[str] = Field(min_length=6, max_length=6)
    package_items: list[str]
    package_gold: int
    package_budget: int = 0
    package_silver: int = 0
    package_copper: int = 0
    description: str = ""
    special: str = ""


class Rules(Model):
    source: str
    pages: dict[str, str]
    backgrounds: dict[str, list[str]]
    careers: list[Career]
    traits: dict[str, tuple[str, int]]
    tables: dict[str, dict[int, Row]]
    spells: list[str] = Field(default_factory=list)
    familiars: list[str] = Field(default_factory=list)
    potions: list[str] = Field(default_factory=list)

    @property
    def skills(self):
        return sorted({*(skill for career in self.careers for skill in career.service + career.specialist + career.advanced),
                       *(skill for group in self.backgrounds.values() for skill in group),
                       "Deception", "Alchemy", "Artifice", "Sorcery"})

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


class Ability(Model):
    name: str
    description: str


class Species(Model):
    name: str
    page: str
    description: str
    adjustments: dict[str, int]
    abilities: list[Ability]
    aging: int = 0
    spells: int = 0
    prohibited_skills: list[str] = Field(default_factory=list)
    random_adjustments: list[str] = Field(default_factory=list)
    after_retirement: bool = False


DATA = Path(__file__).parents[1] / "data/soc2"
RULES = Rules.model_validate_json((DATA / "barbarian.json").read_bytes())


def standard_rules(*, corrections=False):
    definition = json.loads((DATA / "barbarian.json").read_bytes())
    filenames = ["human-careers.json", "magical-careers.json", "human-shared.json"]
    if corrections:
        filenames.append("human-3-corrections.json")
    for filename in filenames:
        extra = json.loads((DATA / filename).read_bytes())
        definition["careers"].extend(extra.get("careers", []))
        definition["tables"].update(extra.get("tables", {}))
        definition["pages"].update(extra.get("pages", {}))
        for career in definition["careers"]:
            career.update(extra.get("career_updates", {}).get(career["id"], {}))
        for key in ("spells", "familiars", "potions"):
            if key in extra:
                definition[key] = extra[key]
    definition["careers"].sort(key=lambda career: int(definition["pages"][career["event_table"]]))
    return Rules.model_validate_json(json.dumps(definition))


HUMAN_RULES_V2 = standard_rules()
HUMAN_RULES = standard_rules(corrections=True)
HUMAN_SPECIES = Species(name="Human", page="24–33", description="The standard human lifepath with twelve careers and a background skill.",
                        adjustments={}, abilities=[])
SPECIES = {"human": HUMAN_SPECIES, **TypeAdapter(dict[str, Species]).validate_json((DATA / "species.json").read_bytes())}
_species_careers = json.loads((DATA / "species-careers.json").read_bytes())
_species_shared = HUMAN_RULES.model_dump()
_species_shared["tables"]["City"][4]["effects"][0]["hazard"] = "disease"
_species_shared["tables"]["City"][5]["effects"][0]["hazard"] = "fire"
SPECIES_RULES = Rules.model_validate_json(json.dumps({
    **_species_shared,
    "careers": [career.model_dump() for career in HUMAN_RULES.careers] + _species_careers["careers"],
    "pages": {**HUMAN_RULES.pages, **_species_careers["pages"]},
    "tables": {**_species_shared["tables"], **_species_careers["tables"]},
}))
CAREERS = {career.id: career for career in RULES.careers}
SKILLS = RULES.skills


MAGIC = {"Alchemy", "Artifice", "Sorcery"}

GENERATION_TABLES = json.loads((DATA / "generation-options.json").read_bytes())
CAMPAIGN_PACKAGES = GENERATION_TABLES["packages"]
LEGACY_CAMPAIGN_PACKAGES = {
    **CAMPAIGN_PACKAGES,
    "Military": [skill for skill in CAMPAIGN_PACKAGES["Military"] if skill != "Battle"],
}
RANK_TABLES = GENERATION_TABLES["rank"]



class Options(Model):
    generation: Literal["fixed", "rolled", "points"] = "fixed"
    cap_three: bool = False
    training: Literal["choose", "roll"] = "choose"
    term_length: Literal["fixed", "d6", "2d3"] = "fixed"
    switching: bool = False
    switch_penalty: Literal["old", "new", "none"] = "new"
    rank: bool = False
    campaign_packages: bool = False
    nonhuman_human_careers: bool = False


class Entry(Model):
    career: str | None = None
    id: int
    term: int
    text: str
    dice: list[int] = Field(default_factory=list)
    modifier: int = 0
    total: int | None = None
    target: int | None = None
    success: bool | None = None
    advantage: bool = False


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
    career: str | None = None
    term: int
    reason: str
    delta: int


class Term(Model):
    career: str | None = None
    number: int
    start_age: int
    end_age: int


class CareerRank(Model):
    base: str
    modifier: int
    promotions: int
    title: str


class Pending(Model):
    id: int
    prompt: str
    options: dict[str, list[Effect]]


class Scene(Model):
    kind: Literal["event", "aging", "benefit", "trait"]
    first_entry: int
    before_stats: dict[str, int] = Field(default_factory=dict)


class TraitPick(Model):
    name: str = Field(min_length=1, max_length=200)
    asset_id: int | None = Field(default=None, ge=1)
    description: str | None = Field(default=None, max_length=500)


class State(Model):
    name: str = Field(min_length=1, max_length=100)
    options: Options
    data_version: DataVersion = "barbarian-1"
    phase: Literal[
        "generate", "assign", "background", "career", "service", "train",
        "event", "resolve", "continue", "switch_service", "benefits", "campaign", "traits", "done", "dead", "species_bonus",
    ] = "generate"
    species: str = "human"
    species_transformed: bool = False
    corruption: int = 0
    term_age_advance: int = 0
    mutations: dict[str, dict[str, int]] = Field(default_factory=dict)
    forgotten_spells: int = 0
    scores: list[int] = Field(default_factory=list)
    characteristics: dict[str, int] = Field(default_factory=dict)
    skills: dict[str, int] = Field(default_factory=dict)
    background: str | None = None
    career: str | None = None
    age: int = 14
    terms: list[Term] = Field(default_factory=list)
    picks: int = 0
    stat_bought: bool = False
    event_stage: Literal["event", "aging", "benefit", "trait"] | None = None
    queue: list[Effect] = Field(default_factory=list)
    pending: Pending | None = None
    scene: Scene | None = None
    forced: bool = False
    ledger: list[Ledger] = Field(default_factory=list)
    exchanged: list[str] = Field(default_factory=list)
    package: bool = False
    packaged_careers: list[str] = Field(default_factory=list)
    retirement_rolling: bool = False
    benefit_bonuses: int = 0
    career_bonuses: dict[str, int] = Field(default_factory=dict)
    benefit_source: str | None = None
    campaign_package: str | None = None
    campaign_skill: str | None = None
    ranks: dict[str, CareerRank] = Field(default_factory=dict)
    injury_candidates: list[int] = Field(default_factory=list)
    spell_rewards: int = 0
    known_spells: list[str] = Field(default_factory=list)
    spell_draft: list[str] = Field(default_factory=list)
    thematic_spells: int = 0
    gold: int = 0
    assets: list[Asset] = Field(default_factory=list)
    traits: list[str] = Field(default_factory=list)
    trait_details: dict[str, list[str]] = Field(default_factory=dict)
    signature_weapons: list[int] = Field(default_factory=list)
    deferred_traits: int = 0
    trait_draft: list[TraitPick] = Field(default_factory=list)
    trait_batch: list[TraitPick] = Field(default_factory=list)
    trait_issues: list[str] = Field(default_factory=list)
    log: list[Entry] = Field(default_factory=list)

    @property
    def full_traits(self) -> bool:
        return self.data_version in {"human-4", "human-5", "human-6", SPECIES_VERSION}

    @property
    def expanded(self) -> bool:
        return self.data_version in {"human-5", "human-6", SPECIES_VERSION}

    @property
    def refined(self) -> bool:
        return self.data_version in {"human-6", SPECIES_VERSION}

    @property
    def campaign_packages(self):
        return CAMPAIGN_PACKAGES if self.refined else LEGACY_CAMPAIGN_PACKAGES

    def has_equipment_package(self, career: str) -> bool:
        return career in self.packaged_careers if self.refined else self.package

    @property
    def standard(self) -> bool:
        return self.data_version != "barbarian-1"

    @property
    def rules(self) -> Rules:
        if self.data_version == "human-2":
            return HUMAN_RULES_V2
        if self.data_version == SPECIES_VERSION:
            return SPECIES_RULES
        return HUMAN_RULES if self.standard else RULES

    @property
    def career_rules(self) -> Career:
        return next(career for career in self.rules.careers if career.id == self.career)

    @property
    def spell_allowance(self):
        return max(0, 2 * self.skills.get("Sorcery", 0) + self.spell_rewards + self.species_rules.spells - self.forgotten_spells)

    @property
    def species_rules(self) -> Species:
        return SPECIES[self.species]

    @property
    def trait_allowance(self) -> int:
        return max(0, TRAITS[len(self.terms) - 1] - int(self.species != "human")) if self.terms else 0

    @property
    def adjustments(self) -> dict[str, int]:
        if self.species_rules.after_retirement:
            return {}
        return {
            **self.species_rules.adjustments,
            **{key: entry.total for key in self.species_rules.random_adjustments for entry in self.log
               if entry.text == f"Centaur {key} adjustment"},
        }

    @property
    def aging_modifier(self) -> int:
        return self.species_rules.aging - len(self.terms)

    @property
    def balance(self):
        return sum(entry.delta for entry in self.ledger)

    @property
    def career_balances(self) -> dict[str, int]:
        balances = {}
        for row in self.ledger:
            career = row.career or self.career
            if career:
                balances[career] = balances.get(career, 0) + row.delta
        return balances

    @property
    def available_benefit_bonuses(self) -> int:
        if self.expanded:
            return self.career_bonuses.get(self.benefit_rules.id, 0)
        return self.benefit_bonuses

    @property
    def benefit_rules(self) -> Career:
        return next(career for career in self.rules.careers if career.id == (self.benefit_source or self.career))

    @property
    def term_number(self):
        active = (self.event_stage == "event" or (self.event_stage is None
                  and self.phase in {"service", "switch_service", "train", "event"}))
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
        "roll_step", "acknowledge", "rename", "annotate", "back_to_stats", "spell",
        "spells_batch", "spell_draft", "defer_traits", "roll_service", "roll_training",
        "switch", "switch_service", "roll_switch_service", "benefit_career",
        "campaign_package", "campaign_skill", "skip_campaign", "change_campaign",
        "trait_draft", "traits_batch", "change_species", "roll_species",
    ]
    value: str | None = Field(default=None, max_length=200)
    scores: list[int] | None = Field(default=None, max_length=6)
    spells: list[str] | None = Field(default=None, max_length=128)
    trait_choices: list[TraitPick] | None = Field(default=None, max_length=max(TRAITS))
    choice_id: int | None = None
    asset_id: int | None = Field(default=None, ge=1)
    slot: int | None = Field(default=None, ge=1)
    use_bonus: bool = False
    description: str | None = Field(default=None, max_length=500)


def modifier(score: int) -> int:
    return score // 3 - 2


def begin(name: str, options: Options, data_version: DataVersion = "barbarian-1", species: str = "human") -> State:
    if species not in SPECIES or (species != "human" and data_version != SPECIES_VERSION):
        raise ValueError("This character cannot use the selected species.")
    state = State(name=name, options=options, data_version=data_version, species=species)
    prepare_species(state)
    return state


def prepare_species(state: State):
    if state.data_version == SPECIES_VERSION:
        entry(state, f"Species selected: {state.species_rules.name}.")
    if not set(state.species_rules.random_adjustments) <= state.adjustments.keys():
        state.phase = "species_bonus"
    else:
        prepare_characteristics(state)


def prepare_characteristics(state: State):
    if state.options.generation == "fixed":
        state.scores = ARRAY.copy()
        state.phase = "assign"
    elif state.options.generation == "points" and state.expanded:
        state.phase = "assign"
    else:
        state.phase = "assign" if state.scores else "generate"


def adjusted_characteristics(state: State, scores: dict[str, int]) -> dict[str, int]:
    additions = state.adjustments
    return {key: value + additions.get(key, 0) for key, value in scores.items()}


def apply_revenant(state: State):
    if state.species_rules.after_retirement and not state.species_transformed:
        state.species_transformed = True
        for key, adjustment in state.species_rules.adjustments.items():
            state.characteristics[key] = max(0, state.characteristics[key] + adjustment)
            entry(state, f"{key} is now {state.characteristics[key]}.")
        entry(state, "Returned as a Revenant after mustering out.")
        asset(state, "Referee review: Revenant’s unfinished mission")


def cap(state: State, skill=None):
    if skill in state.species_rules.prohibited_skills:
        return 0
    if state.term_number == 1 and state.phase in {"service", "train", "event", "resolve"} and state.event_stage != "benefit":
        return 2
    return 3 if state.options.cap_three or (state.standard and skill == JACK) else float("inf")


# Core p. 68 requires a particular owned weapon. A generic spending
# allowance does not identify an item and therefore cannot qualify.
WEAPONS = frozenset({
    "battle axe", "short bow", "dagger", "knuckle duster", "sling", "saber",
    "lance", "cutlass", "crossbow", "staff", "short sword", "spear", "cudgel",
})


def signature_choices(state: State):
    return {item.id: item.label for item in state.assets
            if item.id not in state.signature_weapons and item.label.casefold() in WEAPONS}


def trait_catalog(state: State):
    if state.full_traits:
        return reference.TRAITS
    return {name: reference.TRAITS[name] for name in RULES.traits}


def trait_requirements(state: State, name: str):
    ref = reference.TRAITS[name]
    return [
        (key, minimum, (state.characteristics if key in STATS else state.skills).get(key, 0))
        for key, minimum in ref.prerequisites.items()
    ]


def trait_unavailable(state: State, name: str):
    if name not in trait_catalog(state):
        return "This save uses the original trait catalog."
    if name in state.traits and name != "Signature Weapon":
        return "Already selected."
    req = trait_requirements(state, name)
    if req and not any(current >= minimum for _, minimum, current in req):
        return "Requires " + " or ".join(f"{key} {need}+ (current {current})" for key, need, current in req) + "."
    if name == "Familiar" and any(item.label.startswith("Familiar") for item in state.assets):
        return "You already have a familiar."
    if name == "Signature Weapon" and not signature_choices(state):
        return "Requires a specific owned weapon you have not already chosen. An allowance alone does not count."
    return ""


def validate_trait_pick(state: State, pick: TraitPick):
    reason = trait_unavailable(state, pick.name)
    if reason:
        raise ValueError(reason)
    acquisition = reference.TRAITS[pick.name].acquisition if state.full_traits else ""
    if acquisition == "weapon":
        if pick.asset_id not in signature_choices(state) or pick.description is not None:
            raise ValueError("Choose a specific owned weapon.")
    elif acquisition in {"profession", "field of knowledge", "trade"}:
        if not 1 <= len((pick.description or "").strip()) <= 100 or pick.asset_id is not None:
            raise ValueError(f"Enter the {acquisition} (1 to 100 characters).")
    elif pick.asset_id is not None or pick.description is not None:
        raise ValueError("This trait does not take an acquisition choice.")
    return acquisition


def acquire_trait(state: State, pick: TraitPick):
    name = pick.name
    acquisition = validate_trait_pick(state, pick)
    if acquisition == "weapon":
        state.trait_details.setdefault(name, []).append(signature_choices(state)[pick.asset_id])
        state.signature_weapons.append(pick.asset_id)
    elif acquisition in {"profession", "field of knowledge", "trade"}:
        state.trait_details[name] = [pick.description.strip()]
    state.traits.append(name)
    details = state.trait_details.get(name, [])
    entry(state, f"Selected {name} ({details[-1]})." if details else f"Selected {name}.")
    if acquisition in {"allies", "familiar"}:
        open_scene(state, "trait")
        enqueue(state, effect(acquisition))
    elif acquisition == "spells":
        state.spell_rewards += 2
        entry(state, "Gained two additional known spells from the Spells trait.")



def advance_trait_batch(state: State):
    # A scene can change eligibility before the next queued trait is awarded.
    while state.trait_batch and not state.scene:
        pick = state.trait_batch.pop(0)
        try:
            acquire_trait(state, pick)
        except ValueError as error:
            state.trait_issues.append(f"{pick.name} could not be selected. {error} Choose a replacement.")


def select_trait_batch(state: State, choices: list[TraitPick] | None, *, draft: bool):
    allowance = state.trait_allowance - len(state.traits) - state.deferred_traits
    if choices is None or (not draft and not choices) or len(choices) > allowance:
        raise ValueError("Select traits within your remaining allowance.")
    keys = [(pick.name, pick.asset_id if pick.name == "Signature Weapon" else None) for pick in choices]
    if len(set(keys)) != len(keys):
        raise ValueError("Choose each trait once, or a distinct owned weapon for each Signature Weapon.")
    for pick in choices:
        if draft:
            reason = trait_unavailable(state, pick.name)
            if reason:
                raise ValueError(reason)
        else:
            validate_trait_pick(state, pick)
    if draft:
        state.trait_draft = choices
        return
    state.trait_draft = []
    state.trait_issues = []
    state.trait_batch = choices.copy()
    advance_trait_batch(state)

def career_restrictions(state: State, career: Career) -> list[str]:
    dedicated = career.id in SPECIES and career.id != "human"
    if dedicated and career.id != state.species:
        return [f"Reserved for {SPECIES[career.id].name} characters"]
    if not dedicated and state.species not in {"human", "revenant"} and not state.options.nonhuman_human_careers:
        return ["Human careers require referee permission in Generation settings"]
    return [f"{key} {score}+ (current {state.characteristics.get(key, 0)})"
            for key, score in career.prerequisites.items() if state.characteristics.get(key, 0) < score]


def eligible_careers(state: State):
    return [career for career in state.rules.careers if not career_restrictions(state, career)]


def training_tables(state: State):
    career = state.career_rules
    tables = {"Service": career.service, "Specialist": career.specialist}
    if state.characteristics["EDU"] >= 8:
        tables["Advanced Education"] = career.advanced
    return tables


def service_skills(state: State):
    return [skill for skill in state.career_rules.service if state.skills.get(skill, 0) < 1 and cap(state, skill) > 0]


def new_service_skills(state: State):
    return [skill for skill in dict.fromkeys(state.career_rules.service) if skill not in state.skills and cap(state, skill) > 0]


def selections(state: State) -> dict[str, list[str]]:
    """The legal actions and their selectable values, shared by API and UI."""
    phase = state.phase
    if state.scene:
        if state.pending:
            return {"resolve": list(state.pending.options)}
        return {"roll_step": []} if state.queue else {"acknowledge": []}
    if phase in {"dead", "done"}:
        return {}
    if phase in {"generate", "assign", "species_bonus"}:
        actions = {{"generate": "roll_stats", "assign": "assign", "species_bonus": "roll_species"}[phase]: []}
        if state.data_version == SPECIES_VERSION:
            actions["change_species"] = [key for key in SPECIES if key != state.species]
        return actions
    if phase == "background":
        actions = {"background": [f"{name}: {skill}" for name, skills in state.rules.backgrounds.items()
                                  for skill in skills]}
        if state.standard:
            actions["back_to_stats"] = []
        return actions
    if phase == "career":
        eligible = [career.name for career in eligible_careers(state)]
        actions = {"enter": eligible} if eligible else {}
        if state.standard:
            actions["back_to_stats"] = []
        return actions
    if phase == "service":
        if state.expanded and state.options.training == "roll":
            return {"roll_service": []}
        return {"service": service_skills(state)}
    if phase == "switch_service":
        if state.options.training == "roll":
            return {"roll_switch_service": []}
        return {"switch_service": new_service_skills(state)}
    if phase == "train":
        tables = training_tables(state)
        trainable = lambda skill: state.skills.get(skill, 0) < cap(state, skill)
        if state.expanded and state.options.training == "roll":
            available = [name for name, rows in tables.items() if any(map(trainable, rows))]
            actions = {"roll_training": available} if available else {}
        else:
            skills = dict.fromkeys(skill for rows in tables.values() for skill in rows)
            actions = {"train": [skill for skill in skills if trainable(skill)]}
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
            if state.expanded and state.options.switching:
                careers = [career.name for career in eligible_careers(state) if career.id != state.career]
                if careers:
                    actions["switch"] = careers
        return actions
    if phase == "benefits":
        skills = [key for key in state.rules.skills if key not in state.exchanged
                  and state.skills.get(key, 0) < cap(state, key)
                  and (state.standard or key not in MAGIC or key in state.skills)]
        actions = {"gold": [], "material": []}
        if skills and not state.retirement_rolling:
            actions["exchange"] = skills
        if state.expanded:
            balances = state.career_balances
            sources = [career.name for career in state.rules.careers if balances.get(career.id, 0)]
            if len(sources) > 1:
                actions["benefit_career"] = sources
        if not state.has_equipment_package(state.benefit_rules.id):
            actions["package"] = []
        return actions
    if phase == "campaign":
        if not state.campaign_package:
            return {"campaign_package": list(state.campaign_packages), "skip_campaign": []}
        skills = [skill for skill in state.campaign_packages[state.campaign_package] if state.skills.get(skill, 0) < 1]
        actions = {"campaign_skill": skills, "skip_campaign": []} if skills else {"skip_campaign": []}
        actions["change_campaign"] = []
        return actions
    if state.skill_total > state.skill_budget:
        return {"reduce": [key for key, level in state.skills.items() if level > 0]}
    actions = {}
    allowance = state.trait_allowance
    if len(state.traits) + state.deferred_traits < allowance:
        choices = [name for name in trait_catalog(state) if not trait_unavailable(state, name)]
        if choices:
            actions["trait"] = choices
        if state.full_traits:
            actions["defer_traits"] = []
    if len(state.traits) + state.deferred_traits == allowance or not actions:
        if state.standard and len(state.known_spells) < state.spell_allowance:
            actions["spell"] = [spell for spell in state.rules.spells if spell not in state.known_spells]
        else:
            actions["finalize"] = []
    return actions


def entry(state: State, text: str, *, career=None, **roll_fields):
    if state.expanded:
        career = career or (state.benefit_source if state.event_stage == "benefit" else state.career)
    state.log.append(Entry(id=len(state.log) + 1, term=state.term_number, career=career,
                           text=text, **roll_fields))


def roll(state: State, die: Die, text: str, count=2, sides=6, dm=0, target=None, natural=False, advantage=False):
    faces = [die(sides) for _ in range(count + int(advantage))]
    if any(type(face) is not int or not 1 <= face <= sides for face in faces):
        raise ValueError("Die source returned an invalid face.")
    raw = sum(faces) - (min(faces) if advantage else 0)
    total = raw + dm
    success = None if target is None else total >= target
    if natural and raw in (2, 12):
        success = raw == 12
    entry(state, text, dice=faces, modifier=dm, total=total, target=target, success=success, advantage=advantage)
    return total, success


def ledger(state: State, reason: str, delta: int, career=None):
    source = (career or state.career) if state.expanded else None
    balance = state.career_balances.get(source, 0) if source else state.balance
    applied = max(-balance, delta)
    state.ledger.append(Ledger(term=state.term_number, reason=reason, delta=applied, career=source))
    entry(state, f"{reason}: {applied:+d} benefit(s).", career=source)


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
    row = state.rules.tables[name][total]
    entry(state, row.title)
    enqueue(state, *row.effects)


def skill_gain(state: State, key: str):
    state.skills[key] = state.skills.get(key, 0) + 1
    entry(state, f"{key} increased to {state.skills[key]}.")


def event_skill(state: State, key: str):
    if key in state.species_rules.prohibited_skills:
        asset(state, f"Referee review: {state.species_rules.name} cannot learn {key}")
        return
    if state.skills.get(key, 0) < cap(state, key):
        skill_gain(state, key)
        return
    options = {skill: [effect("skill", key=skill)] for skill in state.rules.skills
               if (state.standard or skill not in MAGIC)
               and state.skills.get(skill, 0) < cap(state, skill)}
    if options:
        pause(state, f"{key} is capped. Choose another skill to improve.", options)
    else:
        asset(state, f"Referee review: capped {key} reward")


def relationship(state: State, replacing: bool):
    eligible = {"Ally", "Royal ally", "Noble ally"} if state.standard else {"Ally", "Royal ally"}
    allies = [item for item in state.assets if item.label in eligible]
    if allies:
        item = allies[-1]
        entry(state, f"Lost {item.label.lower()} (relationship #{item.id}).")
        item.notes.pop(str(item.count), None)
        item.count -= 1
        if not item.count:
            state.assets.remove(item)
    if replacing:
        asset(state, "Enemy")


SOCIAL_SKILLS = {"Carousing", "Deception", "Govern", "Leadership", "Liaison", "Steward", "Streetwise"}


def event_check_modifier(state: State, item: CheckEffect) -> int:
    if item.key in STATS:
        return modifier(state.characteristics[item.key])
    species_penalty = 2 if state.species == "troll" and item.key in SOCIAL_SKILLS else 0
    return state.skills.get(item.key, 0) - species_penalty


def event_check_advantage(state: State, item: CheckEffect) -> bool:
    return ((item.hazard, state.species) in {("disease", "dwarf"), ("fire", "draconid")}
            or (state.species == "halfling" and item.key == "Sneak"))


ROLL_EFFECTS = {"table", "check", "gold", "allies", "injury", "injury_detail", "crisis", "aging_roll", "wager_roll", "worst_injury", "material_roll", "familiar", "random_item", "best_injury", "event_training", "shed_tail", "mishap", "mutation", "corruption_weakness", "mishap_result"}


def resolve_effects(state: State, die: Die, *, trigger_roll=False):
    while state.queue and state.pending is None:
        item = state.queue[0]
        op = item.op
        if op == "crisis" and not depleted_characteristics(state):
            state.queue.pop(0)
            continue
        if op == "check" and item.hazard == "disease" and state.species == "insectoid":
            state.queue.pop(0)
            entry(state, "Insectoid immunity prevents the effects of ordinary plague.")
            enqueue(state, *item.passed)
            continue
        if state.scene and op in ROLL_EFFECTS:
            if not trigger_roll:
                return
            trigger_roll = False
        state.queue.pop(0)
        if op == "table":
            table_roll(state, item.key, die)
        elif op == "choice":
            options = {label: effects for label, effects in item.options.items()
                       if not (len(effects) == 1 and effects[0].op in {"skill", "skill_minimum"}
                               and effects[0].key in state.species_rules.prohibited_skills)}
            if not options:
                asset(state, "Referee review: no available species skill reward")
                continue
            if "Lose an ally" in options:
                if not any(a.label in ({"Ally", "Royal ally", "Noble ally"} if state.standard else {"Ally", "Royal ally"})
                           for a in state.assets):
                    del options["Lose an ally"]
                elif not (state.career_balances.get(state.career, 0) if state.expanded else state.balance):
                    del options["Lose a benefit"]
            pause(state, item.prompt, options)
        elif op == "check":
            dm = event_check_modifier(state, item)
            _, success = roll(state, die, f"{item.key} check", dm=dm, target=item.target,
                              natural=item.key != "Unmodified", advantage=event_check_advantage(state, item))
            enqueue(state, *(item.passed if success else item.failed))
        elif op == "skill":
            event_skill(state, item.key)
        elif op == "skill_minimum":
            if item.key in state.species_rules.prohibited_skills:
                asset(state, f"Referee review: {state.species_rules.name} cannot learn {item.key}")
            elif state.skills.get(item.key, 0) < 1:
                skill_gain(state, item.key)
            else:
                entry(state, f"{item.key} remains at {state.skills[item.key]} (already level 1 or higher).")
        elif op == "benefit_bonus":
            state.benefit_bonuses += item.amount
            if state.expanded:
                state.career_bonuses[state.career] = state.career_bonuses.get(state.career, 0) + item.amount
            entry(state, f"Earned +1 on {item.amount} separate benefit roll(s).")
        elif op == "wager":
            options = {"Do not wager": []}
            options.update({f"Wager {amount} benefit(s)": [effect("wager_roll", amount=amount)]
                            for amount in range(1, (state.career_balances.get(state.career, 0) if state.expanded else state.balance) + 1)})
            pause(state, "Choose how many accrued benefits to wager on Carousing 8+.", options)
        elif op == "wager_roll":
            _, won = roll(state, die, "Carousing wager", dm=state.skills.get("Carousing", 0),
                          target=8, natural=True)
            ledger(state, "Gambling winnings" if won else "Gambling loss",
                   max(1, item.amount // 2) if won else -item.amount)
        elif op in {"worst_injury", "best_injury"}:
            state.injury_candidates.append(injury_roll(state, die))
            if len(state.injury_candidates) == 1:
                enqueue(state, item)
            else:
                result = (max if op == "best_injury" else min)(state.injury_candidates)
                state.injury_candidates.clear()
                comparison = "higher" if op == "best_injury" else "lower"
                entry(state, f"Apply the {comparison} injury Effect ({result:+d}) only.")
                apply_injury(state, die, result)
        elif op == "event_training":
            face, _ = roll(state, die, "Academic Advanced Education", count=1)
            event_skill(state, state.career_rules.advanced[face - 1])
        elif op == "shed_tail":
            weeks, _ = roll(state, die, "Tail regrowth in weeks")
            asset(state, f"Referee review: tail regrows in {weeks} weeks")
        elif op in {"mishap", "mutation", "corruption_weakness", "mishap_result", "mutation_result"}:
            from app.engine import soc2_mishaps
            soc2_mishaps.resolve(state, item, die)
        elif op == "material_roll":
            material_roll(state, die, item.amount)
        elif op == "material":
            material_reward(state, item.key)
        elif op == "familiar":
            if any(a.label.startswith("Familiar: ") for a in state.assets):
                material_reward(state, "Magic Item")
            else:
                group, _ = roll(state, die, "Familiar group", count=1)
                index, _ = roll(state, die, "Familiar result", count=1)
                asset(state, "Familiar: " + state.rules.familiars[(6 if group >= 4 else 0) + index - 1])
        elif op == "random_item":
            tens, _ = roll(state, die, "Potion tens", count=1)
            units, _ = roll(state, die, "Potion units", count=1)
            asset(state, "Potion: " + state.rules.potions[((tens - 1) // 2) * 6 + units - 1])
        elif op in {"spell_item", "spirit_spell"}:
            state.spell_rewards += 1
            if op == "spirit_spell":
                state.thematic_spells += 1
                if state.full_traits:
                    asset(state, "Referee review: Spirit-animal spell choice")
                entry(state, "Gained one spell related to your spirit animal; confirm its theme with the referee when selecting spells.")
            else:
                entry(state, "Gained one additional known spell; select it when finalizing.")
        elif op == "land":
            material_reward(state, "Holding" if state.career == "noble" else "Freehold")
        elif op == "referee":
            asset(state, "Referee review: " + item.key)
        elif op == "stat":
            before = state.characteristics[item.key]
            floor = min(1, before) if state.expanded else 1
            state.characteristics[item.key] = max(floor, before + item.amount)
            entry(state, f"{item.key} is now {state.characteristics[item.key]}.")
        elif op == "benefit":
            ledger(state, "Event adjustment", item.amount)
        elif op == "lose_benefits":
            if state.expanded:
                for career, balance in state.career_balances.items():
                    if balance:
                        ledger(state, "All accrued benefits lost", -balance, career)
            else:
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
            result, _ = roll(state, die, "Aging", dm=state.aging_modifier)
            if result >= 1:
                entry(state, "Aging has no effect this term.")
            aging(state, result)
        elif op == "injury_reduce":
            before = state.characteristics[item.key]
            floor = min(1, before) if state.expanded else 1
            state.characteristics[item.key] = max(floor, before - item.amount)
            entry(state, f"Injury reduced {item.key} to {state.characteristics[item.key]}.")
        elif op == "aging_reduce":
            state.characteristics[item.key] = max(0, state.characteristics[item.key] - item.amount)
            entry(state, f"Aging reduced {item.key} to {state.characteristics[item.key]}.")
        elif op == "crisis":
            crisis(state, die)
        else:
            raise ValueError(f"Unsupported effect: {op}")


def injury_roll(state: State, die: Die):
    total, _ = roll(state, die, "Injury check", dm=modifier(state.characteristics["END"])
                    - int(state.career_rules.martial), target=8)
    return total - 8


def injury(state: State, die: Die):
    apply_injury(state, die, injury_roll(state, die))


def apply_injury(state: State, die: Die, result: int):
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


def open_scene(state: State, kind: Literal["event", "aging", "benefit", "trait"]):
    state.event_stage = kind
    state.scene = Scene(kind=kind, first_entry=len(state.log) + 1,
                        before_stats=state.characteristics.copy())
    state.phase = "resolve"


def finish_term(state: State, die: Die):
    number = state.term_number
    years = 4
    if state.expanded and state.options.term_length != "fixed":
        d6 = state.options.term_length == "d6"
        years, _ = roll(state, die, "Term length", count=1 if d6 else 2, sides=6 if d6 else 3)
    state.event_stage = "aging"
    state.terms.append(Term(number=number, career=state.career if state.expanded else None,
                            start_age=state.age - state.term_age_advance, end_age=state.age + years))
    state.term_age_advance = 0
    state.age += years
    entry(state, f"Term {number} completed at age {state.age}.")
    return number


def acknowledge(state: State, die: Die):
    kind = state.scene.kind
    state.scene = None
    if kind == "event" and finish_term(state, die) >= 4:
        open_scene(state, "aging")
        enqueue(state, effect("aging_roll"))
        return
    state.event_stage = None
    if state.phase == "dead":
        return
    if kind == "benefit":
        next_retirement_step(state)
    elif kind == "trait":
        state.phase = "traits"
        advance_trait_batch(state)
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


def depleted_characteristics(state: State):
    before = state.scene.before_stats if state.expanded and state.scene else {}
    return [key for key in STATS if state.characteristics.get(key) == 0 and before.get(key, 1) > 0]


def crisis(state: State, die: Die):
    depleted = depleted_characteristics(state)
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
        number = finish_term(state, die)
        if number >= 4:
            result, _ = roll(state, die, "Aging", dm=state.aging_modifier)
            aging(state, result)
        resolve_effects(state, die)
        if state.pending:
            return
    if state.phase != "dead":
        if state.event_stage == "benefit":
            next_retirement_step(state)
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
            if cap(state, key) > 0:
                state.skills.setdefault(key, 0)


def next_retirement_step(state: State):
    if state.balance:
        state.phase = "benefits"
        if state.expanded and not state.career_balances.get(state.benefit_source, 0):
            state.benefit_source = next(career for career, count in state.career_balances.items() if count)
    else:
        apply_revenant(state)
        state.phase = "campaign" if state.expanded and state.options.campaign_packages else "traits"


def start_switch(state: State, destination: Career):
    old = state.career
    state.career = destination.id
    entry(state, f"Switched to {destination.name}.")
    start_term(state)
    if new_service_skills(state):
        state.phase = "switch_service"
    else:
        entry(state, "You already know every Service skill in this career.")
    penalty = state.options.switch_penalty
    if penalty != "none":
        # The new term's credit covers a switch when no old rolls remain.
        source = old if penalty == "old" and state.career_balances[old] else destination.id
        reason = "Career switch cost"
        if penalty == "old" and source != old:
            reason += " (old career had no benefits left)"
        ledger(state, reason, -1, source)


def finish_training_pick(state: State):
    state.picks -= 1
    if state.picks == 0:
        state.phase = "event"


def determine_ranks(state: State, die: Die):
    for career_id in dict.fromkeys(term.career for term in state.terms):
        if career_id not in RANK_TABLES["titles"]:
            continue
        career = next(career for career in state.rules.careers if career.id == career_id)
        titles = RANK_TABLES["titles"][career_id]
        minima = RANK_TABLES["noble_soc_minima" if career_id == "noble" else "soc_minima"]
        base = max(0, sum(state.characteristics["SOC"] >= minimum for minimum in minima) - 1)
        total, _ = roll(state, die, f"{career.name} rank modifier")
        adjustment = RANK_TABLES["modifiers"][total - 2]
        promotions = sum(row.career == career_id and row.reason == "Spent on exchange"
                         for row in state.ledger) // 2
        rank = min(len(titles) - 1, max(0, base + adjustment + promotions))
        state.ranks[career_id] = CareerRank(base=titles[base], modifier=adjustment,
                                           promotions=promotions, title=titles[rank])
        entry(state, f"{career.name} rank: {titles[rank]}.")


def start_retirement(state: State):
    next_retirement_step(state)
    entry(state, "Retired from the career.")


def material_reward(state: State, label: str):
    if label.startswith("+"):
        amount, key = label.split()
        state.characteristics[key] += int(amount)
        entry(state, f"{key} increased by {int(amount)}.")
    elif label in {"Weapon", "Armor", "Mount", "Steed"}:
        limit = 150 if label == "Steed" else 60
        budget = f"{label} budget (GP)"
        existing = next((item for item in state.assets if item.label == budget), None)
        if existing:
            existing.count += limit
            entry(state, f"{label} budget increased to {existing.count} GP.")
        else:
            asset(state, budget, limit, message=f"Received a {label.lower()} allowance of {limit} GP.")
    elif label == "Barding":
        asset(state, "Referee review: fitted barding")
    elif label in {"Hound", "Instrument"}:
        choices = ("War dog", "Hunting dog") if label == "Hound" else ("Scientific instruments", "Healing instruments")
        pause(state, f"Choose a {label.lower()} reward.",
              {key: [effect("asset", key=key, amount=1)] for key in choices})
    elif label == "Familiar":
        if any(a.label.startswith("Familiar: ") for a in state.assets):
            material_reward(state, "Magic Item")
        else:
            enqueue(state, effect("familiar"))
    elif label == "Spell":
        enqueue(state, effect("spell_item"))
    elif label == "Ship" and any(a.label.startswith("Ship: ") for a in state.assets):
        entry(state, "You already have a ship. Reroll this material benefit without spending another benefit.")
        enqueue(state, effect("material_roll", amount=0))
    else:
        details = {
            "Ship": "Ship: small galley or sailing ship (referee details)",
            "Retainer": "Retainer (highest relevant skill 1, morale +2, normal wage)",
            "Freehold": "Freehold (referee details; rental 10 GP/month)",
            "Holding": "Holding (referee details; revenue 150 GP/season)",
            "Magic Item": "Magic Item (referee-selected single-use item)",
        }
        asset(state, details.get(label, label))


def material_roll(state: State, die: Die, bonus: int = 0):
    total, _ = roll(state, die, "Material roll", count=1, dm=bonus)
    material_reward(state, state.benefit_rules.materials[min(total, 6) - 1])


def spend(state: State, kind: str, value: str | None, die: Die, *, use_bonus=False):
    career = state.benefit_rules
    if use_bonus and (not state.standard or kind not in {"gold", "material"} or not state.available_benefit_bonuses):
        raise ValueError("No benefit-roll bonus is available for this action.")
    bonus = int(use_bonus)
    state.benefit_bonuses -= bonus
    if state.expanded and bonus:
        state.career_bonuses[career.id] -= bonus
    if state.standard and kind in {"gold", "material"}:
        state.retirement_rolling = True
    ledger(state, f"Spent on {kind}", -1, career.id)
    if state.standard and kind == "material":
        material_roll(state, die, bonus)
        resolve_effects(state, die)
    elif kind == "gold":
        face, _ = roll(state, die, "Gold roll", count=1, dm=bonus)
        gold = career.gold[min(face, 6) - 1]
        state.gold += gold
        entry(state, f"Gained {gold} GP.")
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
        if state.refined:
            state.packaged_careers.append(career.id)
        if career.package_budget:
            asset(state, f"{career.name} equipment package budget (GP)", career.package_budget)
        for label in career.package_items:
            asset(state, label)
        state.gold += career.package_gold
        if not career.package_budget:
            entry(state, f"Equipment package includes {career.package_gold} GP.")
        for unit, coins in (("SP", career.package_silver), ("CP", career.package_copper)):
            if coins:
                asset(state, unit, coins, message=f"Equipment package includes {coins} {unit}.")
    if state.scene is None and state.pending is None and state.balance == 0:
        if state.data_version == SPECIES_VERSION:
            next_retirement_step(state)
        else:
            state.phase = "traits"


def asset_category(item: Asset) -> str:
    label = item.label
    if label in {"Ally", "Royal ally", "Noble ally", "Enemy", "Noble enemy", "SOC relationship allowance (contact)"}:
        return "Relationships"
    if label in {"Language", "Additional language", "Standard human language"} or label.startswith("Standard species language: "):
        return "Languages"
    if label in {"Hand lost", "Eye lost", "Foot lost", "Severe scars", "Finger lost",
                 "Teeth lost", "Physical injury", "Visible scars"}:
        return "Injuries"
    if label.startswith("Referee review") or label == "Memory gap":
        return "Referee notes"
    if label.startswith(("Magic Item", "Potion: ")):
        return "Magical items and potions"
    if label.endswith(" budget (GP)"):
        return "Material allowances"
    if label.startswith(("Familiar: ", "Retainer")):
        return "Familiars and retainers"
    if label.startswith(("Holding", "Freehold", "Ship:")):
        return "Material allowances"
    return "Equipment"


def annotatable(item: Asset):
    return (asset_category(item) in {"Relationships", "Languages", "Referee notes", "Material allowances"}
            or item.label.startswith(("Magic Item", "Familiar:", "Retainer")))


def annotation_slots(item: Asset) -> int:
    return 1 if item.label.endswith(" budget (GP)") else item.count


def update_details(state: State, action: Action):
    if any(value is not None for value in (action.choice_id, action.scores, action.spells, action.trait_choices)):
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
    if (item is None or not annotatable(item)
            or action.slot is None or action.slot > annotation_slots(item)):
        raise ValueError("Choose a reward that can be named or annotated.")
    item.notes[str(action.slot)] = AssetNote(name=name, description=(action.description or "").strip())


def advance(state: State, action: Action, die: Die, *, interactive=False):
    """Apply one validated action. Callers commit only after success."""
    kind, value = action.kind, action.value
    if action.use_bonus and kind not in {"gold", "material"}:
        raise ValueError("Roll bonuses only apply to gold or materials.")
    if interactive and kind in {"rename", "annotate"}:
        update_details(state, action)
        return state
    if action.slot is not None or (kind != "trait" and (action.asset_id is not None or action.description is not None)):
        raise ValueError("Unexpected asset details.")
    if kind not in {"spells_batch", "spell_draft"} and action.spells is not None:
        raise ValueError("Spell lists are only accepted for batch selection.")
    allowed = selections(state)
    batch = {"spells_batch": "spell", "spell_draft": "spell", "traits_batch": "trait", "trait_draft": "trait"}
    if kind not in {"traits_batch", "trait_draft"} and action.trait_choices is not None:
        raise ValueError("Trait lists are only accepted for batch selection.")
    action_key = batch.get(kind, kind)
    if action_key not in allowed:
        raise ValueError("This action is unavailable in the current phase.")
    values = [] if kind in batch else allowed[kind]
    if (values and value not in values) or (not values and value is not None):
        raise ValueError("Select one of the available options.")
    if kind != "assign" and action.scores is not None:
        raise ValueError("Scores are only accepted during assignment.")
    if kind != "resolve" and action.choice_id is not None:
        raise ValueError("Choice ID is only accepted when resolving a pending choice.")
    if kind == "change_species":
        state.species = value
        state.characteristics.clear()
        prepare_species(state)
    elif kind == "roll_species":
        for key in state.species_rules.random_adjustments:
            roll(state, die, f"Centaur {key} adjustment", count=1)
        prepare_characteristics(state)
    elif kind == "roll_stats":
        state.scores = [roll(state, die, f"Characteristic roll {i}")[0] for i in range(1, 7)]
        state.phase = "assign"
    elif kind == "back_to_stats":
        state.phase = "assign"
        state.background = None
        state.skills.clear()
        entry(state, "Returned to characteristic assignment before career entry.")
    elif kind == "assign":
        if state.expanded and state.options.generation == "points":
            if action.scores is None or len(action.scores) != len(STATS) or min(action.scores) < 0 or sum(action.scores) != POINT_TOTAL:
                raise ValueError("Assign exactly 42 points across all six characteristics.")
            if state.refined and any(not POINT_MIN <= score <= POINT_MAX for score in action.scores):
                raise ValueError("Each starting characteristic must be between 2 and 12.")
        elif action.scores is None or sorted(action.scores) != sorted(state.scores):
            raise ValueError("Assign each generated score exactly once.")
        first_assignment = not state.characteristics
        state.characteristics = adjusted_characteristics(state, dict(zip(STATS, action.scores)))
        entry(state, "Assigned characteristics.")
        if state.species == "human":
            state.phase = "background"
        else:
            if state.adjustments:
                summary = ", ".join(f"{key} {amount:+d}" for key, amount in state.adjustments.items())
                entry(state, f"{state.species_rules.name} starting adjustments: {summary}.")
            if state.species_rules.spells and first_assignment:
                entry(state, f"Gained {state.species_rules.spells} innate starting spells.")
            state.background = state.species_rules.name
            state.phase = "career"
    elif kind == "background":
        state.background, skill = value.split(": ", 1)
        entry(state, f"Background: {state.background}.")
        skill_gain(state, skill)
        state.phase = "career"
    elif kind == "enter":
        state.career = next(career.id for career in state.rules.careers if career.name == value)
        ledger(state, "Initial career benefit", 1)
        start_term(state)
    elif kind in {"service", "roll_service"}:
        if kind == "roll_service":
            face, _ = roll(state, die, "Initial Service training", count=1)
            value = state.career_rules.service[face - 1]
            if value not in service_skills(state):
                if value in state.species_rules.prohibited_skills:
                    entry(state, f"{value} is unavailable to this species. Roll again for initial Service training.")
                else:
                    entry(state, f"{value} already has level 1. Roll again for initial Service training.")
                return state
        skill_gain(state, value)
        state.phase = "train"
    elif kind in {"switch_service", "roll_switch_service"}:
        if kind == "roll_switch_service":
            face, _ = roll(state, die, "New career Service skill", count=1)
            value = state.career_rules.service[face - 1]
            if value not in new_service_skills(state):
                if value in state.species_rules.prohibited_skills:
                    entry(state, f"{value} is unavailable to this species. Roll again for the new career Service skill.")
                else:
                    entry(state, f"You already know {value}. Roll again for the new career Service skill.")
                return state
        state.skills[value] = 0
        entry(state, f"New career Service skill: {value} 0.")
        state.phase = "train"
    elif kind == "roll_training":
        face, _ = roll(state, die, f"{value} training", count=1)
        skill = training_tables(state)[value][face - 1]
        if state.skills.get(skill, 0) < cap(state, skill):
            skill_gain(state, skill)
            finish_training_pick(state)
        else:
            reason = "is unavailable to this species" if skill in state.species_rules.prohibited_skills else "is at the skill cap"
            entry(state, f"{skill} {reason}. Roll again without spending a training pick.")
    elif kind in {"train", "raise_stat"}:
        if kind == "train":
            skill_gain(state, value)
        else:
            state.characteristics[value] += 1
            state.stat_bought = True
            entry(state, f"Training raised {value} to {state.characteristics[value]}.")
        finish_training_pick(state)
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
        acknowledge(state, die)
    elif kind == "resolve":
        if action.choice_id != state.pending.id:
            raise ValueError("This choice is stale.")
        enqueue(state, *state.pending.options[value])
        state.pending = None
        entry(state, f"Chose {value}.")
        settle(state, die)
    elif kind == "continue":
        start_term(state)
    elif kind == "switch":
        start_switch(state, next(career for career in state.rules.careers if career.name == value))
    elif kind == "retire":
        start_retirement(state)
    elif kind == "benefit_career":
        state.benefit_source = next(career.id for career in state.rules.careers if career.name == value)
    elif kind == "campaign_package":
        state.campaign_package = value
        entry(state, f"Selected the {value} campaign package.")
    elif kind == "change_campaign":
        state.campaign_package = None
        entry(state, "Returned to campaign package selection.")
    elif kind == "campaign_skill":
        state.campaign_skill = value
        skill_gain(state, value)
        state.phase = "traits"
    elif kind == "skip_campaign":
        state.phase = "traits"
        entry(state, "Skipped the campaign skill package.")
    elif kind in {"gold", "material", "exchange", "package"}:
        if interactive:
            open_scene(state, "benefit")
        spend(state, kind, value, die, use_bonus=action.use_bonus)
    elif kind == "reduce":
        state.skills[value] -= 1
        entry(state, f"Reduced {value} to {state.skills[value]} for the final skill limit.")
    elif kind == "trait":
        acquire_trait(state, TraitPick(name=value, asset_id=action.asset_id, description=action.description))
        state.trait_draft = [pick for pick in state.trait_draft if pick.name != value]
    elif kind in {"traits_batch", "trait_draft"}:
        select_trait_batch(state, action.trait_choices, draft=kind == "trait_draft")
    elif kind == "defer_traits":
        state.trait_draft = []
        state.trait_issues = []
        count = state.trait_allowance - len(state.traits)
        state.deferred_traits = count
        reason = "deferred by player" if "trait" in allowed else "no currently eligible trait"
        asset(state, f"Referee review: remaining trait selection ({reason})", count)
    elif kind in {"spell", "spells_batch", "spell_draft"}:
        spells = [value] if kind == "spell" else action.spells
        if (spells is None or (not spells and kind != "spell_draft")
                or len(spells) != len(set(spells)) or set(spells) - set(allowed["spell"])
                or len(state.known_spells) + len(spells) > state.spell_allowance):
            raise ValueError("Choose unique, available spells within your remaining allowance.")
        if kind == "spell_draft":
            state.spell_draft = spells
            entry(state, f"Saved a spell draft with {len(spells)} selections.")
        else:
            state.known_spells.extend(spells)
            state.spell_draft = [spell for spell in state.spell_draft if spell not in spells]
            for spell in spells:
                entry(state, f"Learned {spell}.")
    elif kind == "finalize":
        if state.expanded and state.options.rank:
            determine_ranks(state, die)
        missing = state.trait_allowance - len(state.traits) - state.deferred_traits
        if missing:
            asset(state, "Referee review: remaining trait selection", missing)
        if state.standard:
            language = ("Standard human language" if state.species in {"human", "revenant"}
                        else f"Standard species language: {state.species_rules.name}")
            asset(state, language)
        for stat, label in (("EDU", "Additional language"), ("SOC", "SOC relationship allowance (contact)")):
            count = modifier(state.characteristics[stat])
            if count > 0:
                asset(state, label, count)
        state.phase = "done"
        entry(state, "Completed character creation.")
    return state
