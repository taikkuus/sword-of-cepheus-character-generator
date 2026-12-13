"""Transport-independent save validation, actions, and presentation."""

from collections.abc import Iterator
from typing import Annotated, Literal
from uuid import uuid4

from pydantic import Field, StringConstraints

from app.engine import soc2 as engine
from app.engine import soc2_presentation as presentation

MAX_REQUEST = 1024 * 1024
MAX_SAVE = MAX_REQUEST - 8 * 1024


def get_rules_version() -> engine.DataVersion:
    return engine.LATEST_HUMAN_VERSION


class RulesError(Exception):
    def __init__(self, status, detail):
        super().__init__(detail)
        self.status = status
        self.detail = detail


UuidText = Annotated[str, StringConstraints(pattern=r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$")]
Revision = Annotated[int, Field(ge=0, le=512)]
Face = Annotated[int, Field(ge=1, le=6)]


class Create(engine.Model):
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
    options: engine.Options = Field(default_factory=engine.Options)
    species: str | None = Field(default=None, max_length=32)


class Command(engine.Model):
    action_id: UuidText
    revision: Revision
    action: engine.Action


class Receipt(engine.Model):
    command: Command
    dice: list[Face] = Field(max_length=64)


class Save(engine.Model):
    ruleset: Literal["sword-of-cepheus-2e"] = "sword-of-cepheus-2e"
    schema_version: Literal[1, 2]
    origin_name: str | None = Field(default=None, min_length=1, max_length=100)
    origin_species: str = "human"
    legacy_revision: Revision = 0
    data_version: engine.DataVersion = "barbarian-1"
    id: UuidText
    revision: Revision
    state: engine.State
    journal: list[Receipt] = Field(max_length=512)


def replay_dice(faces: list[int]) -> tuple[engine.Die, Iterator[int]]:
    remaining = iter(faces)

    def die(sides):
        face = next(remaining, None)
        if face is None or face > sides:
            raise ValueError("Save contains missing or invalid dice.")
        return face

    return die, remaining


def replay(save: Save, revision: int, history=None) -> engine.State:
    state = engine.begin(save.origin_name or save.state.name, save.state.options, save.data_version, save.origin_species)
    seen = set()
    for index, receipt in enumerate(save.journal[:revision]):
        command = receipt.command
        if command.revision != index or command.action_id in seen:
            raise ValueError("Save contains an invalid action sequence.")
        seen.add(command.action_id)
        die, remaining = replay_dice(receipt.dice)
        if save.schema_version == 2 and index == save.legacy_revision:
            upgrade_state(state)
        if history is not None:
            stats, offset = state.characteristics.copy(), len(state.log)
            if state.pending and command.action.kind == "resolve":
                effects = state.pending.options.get(command.action.value, [])
            elif command.action.kind == "event" and len(receipt.dice) >= 2:
                table = state.rules.tables[state.career_rules.event_table]
                effects = table[sum(receipt.dice[:2])].effects
            else:
                effects = state.queue
            check = effects[0] if effects and effects[0].op == "check" else None
        previous_skill = state.skills.get(command.action.value) if command.action.kind == "campaign_skill" else None
        engine.advance(state, command.action, die,
                       interactive=save.schema_version == 2 and index >= save.legacy_revision)
        if history is not None:
            presentation.record_history(history, stats, state.log[offset:], check)
            if command.action.kind == "campaign_skill":
                history[state.log[-1].id] = {"prior_skill": previous_skill}
        if next(remaining, None) is not None:
            raise ValueError("Save contains unused dice.")
    if save.schema_version == 2 and revision <= save.legacy_revision:
        upgrade_state(state)
    return state


def upgrade_state(state: engine.State):
    """Restore context for v1 choices without applying effects or rolling again."""
    if not state.event_stage or not state.pending:
        return
    marker = {
        "event": f"{state.career_rules.event_table} table",
        "aging": "Aging", "benefit": "Spent on material: -1 benefit(s).",
    }[state.event_stage]
    first = next((entry.id for entry in reversed(state.log) if entry.text == marker), state.pending.id)
    state.scene = engine.Scene(kind=state.event_stage, first_entry=first,
                               before_stats=state.characteristics.copy())


def validate_save(save: Save):
    if save.origin_species not in engine.SPECIES or (save.data_version != engine.SPECIES_VERSION and save.origin_species != "human"):
        raise ValueError("The original species does not match the rules profile.")
    if save.revision != len(save.journal):
        raise ValueError("Save revision and history disagree.")
    if save.schema_version == 1:
        if save.data_version != "barbarian-1" or save.origin_name is not None or save.legacy_revision:
            raise ValueError("Unexpected migration fields in version 1.")
    elif (save.origin_name is None or save.legacy_revision > save.revision
          or (save.data_version != "barbarian-1" and save.legacy_revision)):
        raise ValueError("Invalid save migration boundary.")
    if replay(save, save.revision) != save.state:
        raise ValueError("The saved character does not match its action history.")


def migrate(save: Save) -> Save:
    if save.schema_version == 1:
        validate_save(save)
        save.schema_version = 2
        save.origin_name = save.state.name
        save.legacy_revision = save.revision
        upgrade_state(save.state)
    return save


def view(save: Save, *, include_save=True):
    state = save.state
    history = {}
    if state.campaign_skill or any(entry.success or presentation.STAT_OUTCOME.fullmatch(entry.text) for entry in state.log):
        replay(save, save.revision, history)
    return {
        **(save.model_dump(exclude={"journal"}) if include_save else {}),
        "actions": engine.selections(state),
        "initial_assignment": next((receipt.command.action.scores for receipt in reversed(save.journal)
                                    if receipt.command.action.kind == "assign"), None),
        "scene": presentation.scene_view(state),
        "campaign_packages": state.campaign_packages,
        "point_limits": [engine.POINT_MIN, engine.POINT_MAX] if state.refined else [0, engine.POINT_TOTAL],
        "training_rows": presentation.training_rows(state),
        "rank_details": presentation.rank_details(state),
        "equipment_packages": sorted({row.career or state.career for row in state.ledger
                                      if row.reason == "Spent on package"}),
        "career_balances": state.career_balances if state.expanded else {},
        "benefit_career": state.benefit_rules.id if state.career else None,
        "history_details": history,
        "narrative": {entry.id: details for entry in state.log
                      if (details := presentation.narrative(entry, state))},
        "reward_references": {asset.id: ref for asset in state.assets
                              if (ref := presentation.reward_reference(asset.label))},
        "editable_assets": [asset.id for asset in state.assets if engine.annotatable(asset)],
        "annotation_slots": {asset.id: engine.annotation_slots(asset)
                             for asset in state.assets if engine.annotatable(asset)},
        "trait_choices": {
            "reasons": {name: engine.trait_unavailable(state, name) for name in engine.reference.TRAITS},
            "requirements": {name: engine.trait_requirements(state, name) for name in engine.reference.TRAITS},
            "weapons": engine.signature_choices(state),
        },
        "asset_categories": {asset.id: engine.asset_category(asset) for asset in state.assets},
        "derived": {
            "career_name": state.career_rules.name if state.career else None,
            "stamina": state.stamina, "lifeblood": 2 * state.stamina,
            "modifiers": {key: engine.modifier(value) for key, value in state.characteristics.items()},
            "skill_total": state.skill_total, "skill_budget": state.skill_budget,
            "skill_limit": None if engine.cap(state) == float("inf") else engine.cap(state),
            "benefits": state.balance,
            "benefit_bonuses": state.available_benefit_bonuses if state.career else 0,
            "trait_allowance": state.trait_allowance,
            "species_adjustments": state.adjustments,
            "prohibited_skills": state.species_rules.prohibited_skills,
            "species_spells": state.species_rules.spells,
            "rank_supported": list(engine.RANK_TABLES["titles"]),
            "maximum_terms": engine.MAX_TERMS,
            "next_training_picks": engine.PICKS[len(state.terms)] if len(state.terms) < engine.MAX_TERMS else 0,
            "spell_allowance": state.spell_allowance,
            "career_materials": {career.id: career.materials for career in state.rules.careers},
            "eligible_careers": {career.name: engine.career_restrictions(state, career) for career in state.rules.careers},
        },
    }


def start_save(body: Create, data_version: engine.DataVersion) -> Save:
    species = body.species or "human"
    if body.species is not None:
        if body.species not in engine.SPECIES:
            raise RulesError(422, "Choose a supported species.")
        data_version = engine.SPECIES_VERSION
    return Save(id=str(uuid4()), schema_version=2, origin_name=body.name, origin_species=species, revision=0,
                data_version=data_version, state=engine.begin(body.name, body.options, data_version, species), journal=[])


def checked_save(document: dict) -> Save:
    if document.get("ruleset") != "sword-of-cepheus-2e":
        raise RulesError(422, "Choose a Sword of Cepheus 2e save. Traveller saves are incompatible.")
    version = document.get("schema_version")
    profile = document.get("data_version", "barbarian-1" if version == 1 else None)
    if type(version) is not int or version not in (1, 2) or profile not in (
        "barbarian-1", "human-2", "human-3", "human-4", "human-5", "human-6", engine.SPECIES_VERSION,
    ):
        raise RulesError(422, "This save version is unsupported.")
    try:
        save = Save.model_validate(document)
        if save.schema_version == 2:
            validate_save(save)
        save = migrate(save)
    except (ValueError, TypeError, KeyError, IndexError, RecursionError) as exc:
        raise RulesError(422, "Invalid save or inconsistent character history.") from exc
    return save


def advance_save(save: Save, body: Command, die: engine.Die) -> Save:
    for index, receipt in enumerate(save.journal):
        if receipt.command.action_id == body.action_id:
            if receipt.command != body:
                raise RulesError(409, "This action ID was already used for another command.")
            return save.model_copy(update={
                "revision": index + 1, "state": replay(save, index + 1), "journal": save.journal[:index + 1],
            })
    if save.revision != body.revision:
        raise RulesError(409, "The character changed. Reload the current state.")
    if save.revision >= 512:
        raise RulesError(409, "This save has reached its action limit.")
    faces = []

    def record(sides):
        face = die(sides)
        faces.append(face)
        return face

    try:
        engine.advance(save.state, body.action, record, interactive=True)
    except ValueError as exc:
        raise RulesError(422, str(exc)) from exc
    save.revision += 1
    save.journal.append(Receipt(command=body, dice=faces))
    return save


def process(operation, body, *, dice_for=None, version=engine.LATEST_HUMAN_VERSION):
    """Return the same save/presentation envelope for native and browser transports."""
    if not isinstance(body, dict):
        raise RulesError(422, "Send a JSON object.")
    if operation == "characters":
        try:
            setup = Create.model_validate(body)
        except ValueError as exc:
            raise RulesError(422, "Enter a valid name, species and generation settings.") from exc
        save = start_save(setup, version)
    elif operation in ("resume", "import"):
        save = checked_save(body)
        if operation == "import":
            save.id = str(uuid4())
    elif operation == "actions":
        if body.keys() != {"save", "command"} or not isinstance(body["save"], dict):
            raise RulesError(422, "Send a save and one command.")
        try:
            command = Command.model_validate(body["command"])
        except ValueError as exc:
            raise RulesError(422, "Send a valid action and revision.") from exc
        save = checked_save(body["save"])
        save = advance_save(save, command, dice_for(save, command))
    else:
        raise RulesError(404, "Unknown rules operation.")
    if len(save.model_dump_json().encode()) > MAX_SAVE:
        raise RulesError(413, "This character reached the save size limit. Your previous progress was kept.")
    return {"save": save.model_dump(mode="json"), "presentation": view(save, include_save=False)}
