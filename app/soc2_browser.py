"""Stateless API for browser-owned Fantasy Lifepath saves."""
import hashlib
import hmac
import json
import os
import random
import secrets
from collections.abc import Callable
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import JSONResponse
from starlette.requests import ClientDisconnect

from app import soc2_service as service
from app.soc2_service import get_rules_version

router = APIRouter(prefix="/api/soc2/local")
MAX_REQUEST = service.MAX_REQUEST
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


def command_die(save: service.Save, command: service.Command):
    """Same command and revision produce the same dice on retry with this key."""
    message = f"{save.id}:{command.revision}:{command.action_id}".encode()
    digest = hmac.digest(DICE_KEY, message, hashlib.sha256)
    rng = random.Random(int.from_bytes(digest, "big"))
    return lambda sides: rng.randint(1, sides)


def get_command_die():
    return command_die


def reply(operation, body, *, status_code=200, **options):
    try:
        data = service.process(operation, body, **options)
    except service.RulesError as exc:
        raise HTTPException(exc.status, exc.detail) from exc
    return JSONResponse(data, status_code=status_code, headers={"Cache-Control": "no-store"})


@router.post("/characters", status_code=201)
def create(body: Document, version: Annotated[service.engine.DataVersion, Depends(get_rules_version)]):
    return reply("characters", body, status_code=201, version=version)


@router.post("/resume")
def resume(body: Document):
    return reply("resume", body)


@router.post("/import", status_code=201)
def import_character(body: Document):
    return reply("import", body, status_code=201)


@router.post("/actions")
def apply_action(body: Document,
                 die: Annotated[Callable[[service.Save, service.Command], service.engine.Die], Depends(get_command_die)]):
    return reply("actions", body, dice_for=die)
