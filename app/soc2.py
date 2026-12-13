"""Development-only fantasy file routes for migration and existing fixtures."""
import errno
import fcntl
import os
import stat
import tempfile
from contextlib import contextmanager
from pathlib import Path
from random import SystemRandom
from typing import Annotated
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import Field

from app.engine import soc2 as engine
from app.soc2_pages import pages
from app import soc2_service as service
from app.soc2_service import (
    Command, Create, Receipt, Revision, Save, UuidText, get_rules_version, migrate, replay_dice, view,
)

router = APIRouter()
router.include_router(pages)


class LibraryLookup(engine.Model):
    ids: list[UuidText] = Field(max_length=100)


class DeleteSave(engine.Model):
    revision: Revision
    confirm: bool


def get_die() -> engine.Die:
    random = SystemRandom()
    return lambda sides: random.randint(1, sides)


def save_root() -> Path:
    return Path(os.environ.get("SOC2_SAVE_DIR", "data/soc2/saves"))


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


def as_http(operation, *args):
    try:
        return operation(*args)
    except service.RulesError as exc:
        raise HTTPException(exc.status, exc.detail) from exc


@router.post("/api/soc2/characters", status_code=201)
def create(body: Create, root: Annotated[Path, Depends(save_root)],
           data_version: Annotated[engine.DataVersion, Depends(get_rules_version)]):
    save = as_http(service.start_save, body, data_version)
    write(root, save)
    return view(save)


@router.post("/api/soc2/import", status_code=201)
def import_save(document: dict, root: Annotated[Path, Depends(save_root)]):
    save = as_http(service.checked_save, document)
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
        result = as_http(service.advance_save, save, body, die)
        if result is save:
            write(root, result)
        return view(result)
