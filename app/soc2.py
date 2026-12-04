"""Local fantasy routes and atomic, versioned saves."""
import errno
import fcntl
import os
import stat
import tempfile
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from random import SystemRandom
from typing import Annotated, Literal
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.templating import Jinja2Templates
from pydantic import Field, StringConstraints

from app.engine import soc2 as engine
from app.engine import soc2_presentation as presentation
from app.fantasy_meta import VERSION

router = APIRouter()
pages = APIRouter()
templates = Jinja2Templates(directory=str(Path(__file__).parent / "templates"))
templates.env.globals["fantasy_version"] = VERSION
NOTICE_ROOT = Path(__file__).resolve().parents[1]
NOTICES = {
    "software": NOTICE_ROOT / "LICENSE",
    "ogl": NOTICE_ROOT / "licenses/OGL-1.0a.txt",
    "rules": NOTICE_ROOT / "licenses/RULES-CONTENT.md",
}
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


class LibraryLookup(engine.Model):
    ids: list[UuidText] = Field(max_length=100)


class DeleteSave(engine.Model):
    revision: Revision
    confirm: bool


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


def get_rules_version() -> engine.DataVersion:
    return engine.LATEST_HUMAN_VERSION


def get_die() -> engine.Die:
    random = SystemRandom()
    return lambda sides: random.randint(1, sides)


def save_root() -> Path:
    return Path(os.environ.get("SOC2_SAVE_DIR", "data/soc2/saves"))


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


def write(root: Path, save: Save):
    root.mkdir(parents=True, exist_ok=True)
    path = root / f"{save.id}.json"
    fd, temporary = tempfile.mkstemp(dir=root)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            stream.write(save.model_dump_json())
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        Path(temporary).unlink(missing_ok=True)


def character_path(root: Path, key: UUID) -> Path:
    path = root / f"{key}.json"
    try:
        mode = path.lstat().st_mode
    except FileNotFoundError as exc:
        raise HTTPException(404, "Character not found in this local save directory.") from exc
    if not stat.S_ISREG(mode):
        raise HTTPException(409, "This path does not identify a character save.")
    return path


def read(root: Path, key: UUID) -> Save:
    try:
        save = migrate(Save.model_validate_json(character_path(root, key).read_bytes()))
    except FileNotFoundError as exc:
        raise HTTPException(404, "Character not found in this local save directory.") from exc
    except (ValueError, KeyError, TypeError) as exc:
        raise HTTPException(409, "This file is not a readable character save.") from exc
    if save.id != str(key):
        raise HTTPException(409, "The saved character ID does not match its file.")
    if save.state.data_version != save.data_version or (
        save.state.career is not None and all(career.id != save.state.career for career in save.state.rules.careers)
    ):
        raise HTTPException(409, "The character save contains inconsistent rules data.")
    return save


@contextmanager
def character_lock(root: Path, key: UUID):
    # Reject unknown IDs before creating a lock. Callers read the save again
    # under the lock in case a competing request deleted it.
    path = character_path(root, key)
    try:
        fd = os.open(root / f"{key}.lock", os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
    except OSError as exc:
        if exc.errno not in (errno.ELOOP, errno.EISDIR):
            raise
        raise HTTPException(409, "This character save cannot be locked.") from exc
    with os.fdopen(fd, "r+b") as lock:
        if not stat.S_ISREG(os.fstat(lock.fileno()).st_mode):
            raise HTTPException(409, "This character save cannot be locked.")
        fcntl.flock(lock, fcntl.LOCK_EX)
        yield path
    # Keep the lock inode available for requests that already opened it.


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


@pages.get("/soc2", response_class=HTMLResponse)
def page(request: Request):
    return templates.TemplateResponse(request, "soc2.html", {
        "catalog": presentation.catalog(),
        "legacy_saves": getattr(request.app.state, "soc2_legacy_saves", False),
    })


@pages.get("/soc2/settings", response_class=HTMLResponse)
def settings_page(request: Request):
    return templates.TemplateResponse(request, "soc2-settings.html")


@pages.get("/soc2/about", response_class=HTMLResponse)
def about_page(request: Request):
    return templates.TemplateResponse(request, "soc2-about.html")


@pages.get("/soc2/help", response_class=HTMLResponse)
def help_page(request: Request):
    return templates.TemplateResponse(request, "soc2-help.html")


@pages.get("/soc2/notices/{notice}")
def license_notice(notice: str):
    path = NOTICES.get(notice)
    if path is None:
        raise HTTPException(404)
    return FileResponse(path, media_type="text/plain; charset=utf-8")


router.include_router(pages)


def start_save(body: Create, data_version: engine.DataVersion) -> Save:
    species = body.species or "human"
    if body.species is not None:
        if body.species not in engine.SPECIES:
            raise HTTPException(422, "Choose a supported species.")
        data_version = engine.SPECIES_VERSION
    return Save(id=str(uuid4()), schema_version=2, origin_name=body.name, origin_species=species, revision=0,
                data_version=data_version, state=engine.begin(body.name, body.options, data_version, species), journal=[])


@router.post("/api/soc2/characters", status_code=201)
def create(body: Create, root: Annotated[Path, Depends(save_root)],
           data_version: Annotated[engine.DataVersion, Depends(get_rules_version)]):
    save = start_save(body, data_version)
    write(root, save)
    return view(save)


def checked_save(document: dict) -> Save:
    if document.get("ruleset") != "sword-of-cepheus-2e":
        raise HTTPException(422, "Choose a Sword of Cepheus 2e save. Traveller saves are incompatible.")
    version = document.get("schema_version")
    profile = document.get("data_version", "barbarian-1" if version == 1 else None)
    if type(version) is not int or version not in (1, 2) or profile not in (
        "barbarian-1", "human-2", "human-3", "human-4", "human-5", "human-6", engine.SPECIES_VERSION,
    ):
        raise HTTPException(422, "This save version is unsupported.")
    try:
        save = Save.model_validate(document)
        if save.schema_version == 2:
            validate_save(save)
        save = migrate(save)
    except (ValueError, TypeError, KeyError, IndexError, RecursionError) as exc:
        raise HTTPException(422, "Invalid save or inconsistent character history.") from exc
    return save


@router.post("/api/soc2/import", status_code=201)
def import_save(document: dict, root: Annotated[Path, Depends(save_root)]):
    save = checked_save(document)
    save.id = str(uuid4())
    write(root, save)
    return view(save)


@router.post("/api/soc2/characters/lookup")
def lookup_characters(body: LibraryLookup, root: Annotated[Path, Depends(save_root)]):
    characters = []
    for key in dict.fromkeys(body.ids):
        try:
            save = read(root, UUID(key))
        except HTTPException as exc:
            characters.append({"id": key, "status": "missing" if exc.status_code == 404 else "unavailable"})
            continue
        state = save.state
        status = {"done": "completed", "dead": "deceased"}.get(state.phase, "in_progress")
        characters.append({
            "id": key, "revision": save.revision, "name": state.name, "age": state.age,
            "career": state.career_rules.name if state.career else None, "status": status,
            **({"species": state.species_rules.name} if state.species != "human" else {}),
        })
    return characters


@router.get("/api/soc2/characters/{key}")
def resume(key: UUID, root: Annotated[Path, Depends(save_root)]):
    return view(read(root, key))


@router.get("/api/soc2/characters/{key}/export")
def export(key: UUID, root: Annotated[Path, Depends(save_root)]) -> Save:
    return read(root, key)


@router.delete("/api/soc2/characters/{key}", status_code=204)
def delete_character(key: UUID, body: DeleteSave, root: Annotated[Path, Depends(save_root)]) -> Response:
    if not body.confirm:
        raise HTTPException(422, "Confirm permanent deletion before deleting the character.")
    with character_lock(root, key) as path:
        save = read(root, key)
        if save.revision != body.revision:
            raise HTTPException(409, "The character changed. Review the latest save before deleting it.")
        path.unlink()
    return Response(status_code=204)


@router.post("/api/soc2/characters/{key}/actions")
def action(key: UUID, body: Command, root: Annotated[Path, Depends(save_root)],
           die: Annotated[engine.Die, Depends(get_die)]):
    with character_lock(root, key):
        save = read(root, key)
        result = advance_save(save, body, die)
        if result is save:
            write(root, result)
        return view(result)


def advance_save(save: Save, body: Command, die: engine.Die) -> Save:
    for index, receipt in enumerate(save.journal):
        if receipt.command.action_id == body.action_id:
            if receipt.command != body:
                raise HTTPException(409, "This action ID was already used for another command.")
            return save.model_copy(update={
                "revision": index + 1, "state": replay(save, index + 1), "journal": save.journal[:index + 1],
            })
    if save.revision != body.revision:
        raise HTTPException(409, "The character changed. Reload the current state.")
    if save.revision >= 512:
        raise HTTPException(409, "This save has reached its action limit.")
    faces = []

    def record(sides):
        face = die(sides)
        faces.append(face)
        return face

    try:
        engine.advance(save.state, body.action, record, interactive=True)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    save.revision += 1
    save.journal.append(Receipt(command=body, dice=faces))
    return save
