"""Source-cited character creation references, separate from the lifepath tables."""
import json
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, TypeAdapter

DATA = Path(__file__).parents[1] / "data/soc2"


class TraitReference(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    page: int
    prerequisites: dict[str, int]
    acquisition: Literal["", "allies", "familiar", "profession", "field of knowledge", "trade", "weapon", "spells"]
    description: str


TRAITS = TypeAdapter(dict[str, TraitReference]).validate_json((DATA / "traits.json").read_bytes())


def load_reference(name):
    return json.loads((DATA / f"{name}.json").read_text(encoding="utf-8"))


class SpellReference(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    category: Literal["Arcane", "Eldritch"]
    pages: str
    range: str
    duration: str
    casting: str
    description: str
    critical: str


SPELLS = TypeAdapter(dict[str, SpellReference]).validate_json((DATA / "spell-reference.json").read_bytes())
REWARDS = load_reference("reward-reference")
