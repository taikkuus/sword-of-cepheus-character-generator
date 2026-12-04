"""Stateless API for browser-owned Fantasy Lifepath saves."""
import hashlib
import hmac
import json
import os
import random
import secrets
from collections.abc import Callable
from typing import Annotated
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import JSONResponse
from starlette.requests import ClientDisconnect

from app import soc2

router = APIRouter(prefix="/api/soc2/local")
MAX_REQUEST = 1024 * 1024
MAX_SAVE = MAX_REQUEST - 8 * 1024
DICE_KEY = os.environ.get("SOC2_DICE_KEY", "").encode() or secrets.token_bytes(32)


async def document(request: Request) -> dict:
    if request.headers.get("content-type", "").partition(";")[0].strip().lower() != "application/json":
        raise HTTPException(415, "Send this character request as application/json.")
    content_length = request.headers.get("content-length")
    if content_length and content_length.isascii() and content_length.isdecimal():
        significant = content_length.lstrip("0") or "0"
        if len(significant) > len(str(MAX_REQUEST)) or int(significant) > MAX_REQUEST:
            raise HTTPException(413, "This character request exceeds 1 MiB.")
    body = bytearray()
    try:
        async for chunk in request.stream():
            if len(body) + len(chunk) > MAX_REQUEST:
                raise HTTPException(413, "This character request exceeds 1 MiB.")
            body.extend(chunk)
        value = json.loads(body)
    except (ValueError, RecursionError, ClientDisconnect) as exc:
        raise HTTPException(422, "Send a valid JSON character request.") from exc
    if not isinstance(value, dict):
        raise HTTPException(422, "Send a JSON object.")
    return value


Document = Annotated[dict, Depends(document)]


def command_die(save: soc2.Save, command: soc2.Command):
    """Same command and revision produce the same dice on retry with this key."""
    message = f"{save.id}:{command.revision}:{command.action_id}".encode()
    digest = hmac.digest(DICE_KEY, message, hashlib.sha256)
    rng = random.Random(int.from_bytes(digest, "big"))
    return lambda sides: rng.randint(1, sides)


def get_command_die():
    return command_die


def packet(save: soc2.Save, status_code=200):
    if len(save.model_dump_json().encode()) > MAX_SAVE:
        raise HTTPException(413, "This character reached the save size limit. Your previous progress was kept.")
    return JSONResponse({
        "save": save.model_dump(mode="json"),
        "presentation": soc2.view(save, include_save=False),
    }, status_code=status_code, headers={"Cache-Control": "no-store"})


@router.post("/characters", status_code=201)
def create(body: Document, version: Annotated[soc2.engine.DataVersion, Depends(soc2.get_rules_version)]):
    try:
        setup = soc2.Create.model_validate(body)
    except ValueError as exc:
        raise HTTPException(422, "Enter a valid name, species and generation settings.") from exc
    return packet(soc2.start_save(setup, version), 201)


@router.post("/resume")
def resume(body: Document):
    return packet(soc2.checked_save(body))


@router.post("/import", status_code=201)
def import_character(body: Document):
    save = soc2.checked_save(body)
    save.id = str(uuid4())
    return packet(save, 201)


@router.post("/actions")
def apply_action(body: Document,
                 die: Annotated[Callable[[soc2.Save, soc2.Command], soc2.engine.Die], Depends(get_command_die)]):
    if body.keys() != {"save", "command"} or not isinstance(body["save"], dict):
        raise HTTPException(422, "Send a save and one command.")
    try:
        command = soc2.Command.model_validate(body["command"])
    except ValueError as exc:
        raise HTTPException(422, "Send a valid action and revision.") from exc
    save = soc2.checked_save(body["save"])
    return packet(soc2.advance_save(save, command, die(save, command)))
