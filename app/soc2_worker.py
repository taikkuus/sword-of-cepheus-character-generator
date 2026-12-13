"""JSON bridge for the dedicated browser rules worker."""
import hashlib
import json
import random

from app import soc2_service as service


def action_die(save, command):
    # The UI generates action_id with Web Crypto. Derive a deterministic stream
    # from it so an interrupted uncommitted action can be retried verbatim.
    key = f"{save.id}:{command.revision}:{command.action_id}".encode()
    dice = random.Random(int.from_bytes(hashlib.sha256(key).digest(), "big"))
    return lambda sides: dice.randint(1, sides)


def dispatch(operation: str, message: str) -> str:
    try:
        if len(message.encode()) > service.MAX_REQUEST:
            raise service.RulesError(413, "This character exceeds the request size limit.")
        try:
            body = json.loads(message)
        except (ValueError, RecursionError) as exc:
            raise service.RulesError(422, "Send a valid JSON object.") from exc
        value = service.process(operation, body, dice_for=action_die)
    except service.RulesError as exc:
        return json.dumps({"ok": False, "status": exc.status, "detail": exc.detail})
    return json.dumps({"ok": True, "value": value}, ensure_ascii=False)
