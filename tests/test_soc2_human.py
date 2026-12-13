"""Deterministic acceptance coverage for the expanded human rules profile."""
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.engine import soc2 as rules
from app.engine import soc2_presentation as presentation
from tests.fantasy_dev import app
from app import soc2 as api


def command(state, kind, value=None, faces=(), **kwargs):
    die, unused = api.replay_dice(list(faces))
    choice = state.pending.id if kind == "resolve" else None
    rules.advance(state, rules.Action(kind=kind, value=value, choice_id=choice, **kwargs),
                  die, interactive=True)
    assert next(unused, None) is None


def ready(career, scores=None, *, data_version=rules.LATEST_HUMAN_VERSION):
    state = rules.begin("Mara", rules.Options(), data_version)
    command(state, "assign", scores=scores or (
        [5, 6, 7, 9, 8, 10] if career.name == "Scholar" else [5, 6, 8, 9, 7, 10]))
    command(state, "background", "Peasantry: Animals")
    command(state, "enter", career.name)
    command(state, "service", rules.selections(state)["service"][0])
    for _ in range(2):
        command(state, "train", rules.selections(state)["train"][0])
    return state


def start_event(state, total):
    first = min(6, total - 1)
    command(state, "event", faces=(first, total - first))


def branches(state, *, nested=False, depth=0):
    """Explore all explicit choices and both ends of every check's dice range."""
    assert depth < 24
    if state.pending:
        for value in state.pending.options:
            clone = state.model_copy(deep=True)
            command(clone, "resolve", value)
            yield from branches(clone, nested=nested, depth=depth + 1)
    elif state.queue:
        item = state.queue[0]
        if item.op == "table" and not nested:
            # Shared rows are tested independently. A benign result verifies the transition.
            outcomes = [(3, 4)]
        elif item.op in {"check", "injury", "worst_injury", "wager_roll", "crisis"}:
            outcomes = [(1, 1), (6, 6)]
        elif item.op in {"familiar", "random_item"}:
            outcomes = [(1, 1), (6, 6)]
        else:
            outcomes = [(1,)] if item.op != "table" else [(3, 4)]
        for faces in outcomes:
            clone = state.model_copy(deep=True)
            command(clone, "roll_step", faces=faces)
            yield from branches(clone, nested=nested, depth=depth + 1)
    else:
        yield state


CAREERS = rules.HUMAN_RULES.careers


@pytest.mark.parametrize("career", CAREERS, ids=lambda career: career.id)
@pytest.mark.parametrize("total", range(2, 13))
def test_each_career_event_and_its_branches(career, total):
    state = ready(career)
    start_event(state, total)
    assert state.age == 14 and state.scene.kind == "event"
    view = presentation.scene_view(state)
    assert view["events"][0]["description"] and view["events"][0]["effects"]
    for result in branches(state):
        assert result.age == 14 and result.balance >= 0
        command(result, "acknowledge")
        assert result.age == 18 and result.terms[0].number == 1


@pytest.mark.parametrize("table", ["Hinterlands", "Village", "City", "Unusual"])
@pytest.mark.parametrize("total", range(2, 13))
def test_each_shared_event_under_human_rules(table, total):
    state = ready(CAREERS[2])  # Noble exercises the Holding branch.
    rules.open_scene(state, "event")
    first = min(6, total - 1)
    die, _ = api.replay_dice([first, total - first])
    rules.table_roll(state, table, die)
    rules.settle(state, die)
    for result in branches(state):
        assert result.balance >= 0
        if table == "Unusual" and total == 3:
            assert any(asset.label.startswith("Holding") for asset in result.assets)
        command(result, "acknowledge")
        assert result.age == 18


@pytest.mark.parametrize("career", CAREERS, ids=lambda career: career.id)
@pytest.mark.parametrize("face", range(1, 7))
def test_each_career_gold_material_and_package(career, face):
    state = ready(career)
    start_event(state, 8 if career.name == "Barbarian" else 12)
    state = next(branches(state))
    command(state, "acknowledge")
    command(state, "retire")
    assert {"package", "material", "gold", "exchange"} <= rules.selections(state).keys()
    balance = state.balance
    for kind in ("gold", "material", "package"):
        clone = state.model_copy(deep=True)
        command(clone, kind, faces=(face,) if kind != "package" else ())
        assert clone.balance == balance - 1 and clone.scene.kind == "benefit"
        if kind == "gold":
            assert clone.gold - state.gold == career.gold[face - 1]
        elif kind == "package":
            assert clone.gold - state.gold == career.package_gold
            assert [item.label for item in clone.assets[len(state.assets):]][:len(career.package_items)] == career.package_items
        else:
            outcomes = list(branches(clone))
            assert outcomes and all(outcome.balance == balance - 1 for outcome in outcomes)


def test_qualifications_and_initial_setup_navigation():
    state = rules.begin("Mara", rules.Options(generation="rolled"), rules.LATEST_HUMAN_VERSION)
    command(state, "roll_stats", faces=[6, 6, 1, 4, 3, 4, 4, 4, 3, 3, 4, 5])
    original = state.scores.copy()
    command(state, "assign", scores=original)
    command(state, "background", "Peasantry: Animals")
    assert not {"Noble", "Scholar", "Shaman"} & set(rules.selections(state)["enter"])
    assert "Sorcerer" in rules.selections(state)["enter"]
    with pytest.raises(ValueError):
        command(state, "enter", "Noble")
    command(state, "back_to_stats")
    assert state.scores == original and not state.skills
    command(state, "assign", scores=[5, 6, 8, 7, 9, 12])
    command(state, "background", "Peasantry: Athletics")
    assert {"Noble", "Scholar", "Shaman"} <= set(rules.selections(state)["enter"])
    assert "Sorcerer" not in rules.selections(state)["enter"]
    command(state, "enter", "Shaman")
    assert state.skills["Athletics"] == 1
    with pytest.raises(ValueError):
        command(state, "back_to_stats")


def test_jack_and_optional_cap_redirect_to_any_eligible_skill():
    state = ready(CAREERS[0])
    state.terms = [rules.Term(number=1, start_age=14, end_age=18)]
    state.age = 18
    state.skills[rules.JACK] = 3
    rules.event_skill(state, rules.JACK)
    assert rules.JACK not in state.pending.options and "Sorcery" in state.pending.options
    state.pending = None
    state.options.cap_three = True
    state.skills["Survival"] = 3
    rules.event_skill(state, "Survival")
    assert "Survival" not in state.pending.options
    assert "Sorcery" in state.pending.options
    command(state, "resolve", "Sorcery")
    assert state.skills["Sorcery"] == 1


def test_scholar_worst_injury_records_both_but_applies_one():
    state = ready(next(c for c in CAREERS if c.id == "scholar"))
    start_event(state, 5)
    command(state, "resolve", "DEX")
    command(state, "roll_step", faces=(1, 1))
    command(state, "roll_step", faces=(6, 6))
    assert state.injury_candidates == [4] and not state.assets
    command(state, "roll_step", faces=(1, 1))
    assert not state.injury_candidates
    command(state, "roll_step", faces=(3,))
    assert [asset.label for asset in state.assets] == ["Eye lost"]
    assert len([entry for entry in state.log if entry.text == "Injury check"]) == 2


def test_sorcerer_religion_familiar_and_spells():
    sorcerer = next(c for c in CAREERS if c.id == "sorcerer")
    state = ready(sorcerer)
    start_event(state, 6)
    command(state, "roll_step", faces=(1, 1))
    assert state.balance == 1 and "Religion" not in state.skills
    command(state, "acknowledge")
    command(state, "retire")
    state.ledger.append(rules.Ledger(term=1, reason="Test reward", delta=2))
    command(state, "material", faces=(3,))
    command(state, "roll_step", faces=(5, 6))
    command(state, "acknowledge")
    command(state, "material", faces=(3,))
    command(state, "acknowledge")
    command(state, "material", faces=(2,))
    command(state, "acknowledge")
    assert [asset.label for asset in state.assets] == [
        "Familiar: Weasel", "Magic Item (referee-selected single-use item)"
    ]
    state.skills["Sorcery"] = 1
    while "trait" in rules.selections(state):
        command(state, "trait", rules.selections(state)["trait"][0])
    assert state.spell_allowance == 3
    for spell in ("Animate Dead", "Tongues", "Binding"):
        command(state, "spell", spell)
    assert rules.selections(state) == {"finalize": []}
    command(state, "finalize")
    assert any(asset.label == "Standard human language" for asset in state.assets)


def test_benefit_bonus_applies_once_and_duplicate_ship_is_free():
    pirate = next(c for c in CAREERS if c.id == "pirate")
    state = ready(pirate)
    start_event(state, 10)
    command(state, "resolve", "Watercraft")
    command(state, "roll_step", faces=(6, 6))
    command(state, "acknowledge")
    command(state, "retire")
    assert state.benefit_bonuses == 1
    command(state, "material", faces=(5,), use_bonus=True)
    assert state.benefit_bonuses == 0
    command(state, "acknowledge")
    assert "exchange" not in rules.selections(state)
    command(state, "material", faces=(6,))
    assert state.balance == 0 and state.queue[0].op == "material_roll"
    command(state, "roll_step", faces=(1,))
    assert state.balance == 0 and sum(item.label.startswith("Ship: ") for item in state.assets) == 1


@pytest.mark.parametrize("faces, delta", [((1, 1), -2), ((6, 6), 1)])
def test_rogue_wager(faces, delta):
    state = ready(next(c for c in CAREERS if c.id == "rogue"))
    start_event(state, 9)
    assert state.skills["Carousing"] >= 1 and state.balance == 2
    command(state, "resolve", "Wager 2 benefit(s)")
    command(state, "roll_step", faces=faces)
    assert state.balance == 2 + delta
    assert presentation.success_chance(0, 8) == 15 / 36
    assert presentation.success_chance(0, 6, natural=False) == 26 / 36


def test_modern_pending_career_save_and_retry(tmp_path):
    remaining = [2, 1, 6, 6]  # Sorcerer event 3, successful Melee 10+.
    app.dependency_overrides[api.save_root] = lambda: tmp_path
    app.dependency_overrides[api.get_die] = lambda: lambda sides: remaining.pop(0)
    try:
        with TestClient(app) as client:
            created = client.post("/api/soc2/characters", json={"name": "Mara"}).json()
            assert created["data_version"] == rules.LATEST_HUMAN_VERSION

            def act(state, kind, **fields):
                address = f'/api/soc2/characters/{state["id"]}/actions'
                payload = {"action_id": str(uuid4()), "revision": state["revision"],
                           "action": {"kind": kind, **fields}}
                result = client.post(address, json=payload)
                assert result.status_code == 200, result.text
                assert client.post(address, json=payload).json() == result.json()
                return result.json()

            state = created
            for action, fields in [
                ("assign", {"scores": [5, 6, 8, 9, 7, 10]}),
                ("background", {"value": "Peasantry: Athletics"}), ("enter", {"value": "Sorcerer"}),
                ("service", {"value": "Sorcery"}), ("train", {"value": "Healing"}),
                ("train", {"value": "Insight"}), ("event", {}),
            ]:
                state = act(state, action, **fields)
            prefix = f'/api/soc2/characters/{state["id"]}'
            assert client.get(prefix).json() == state
            exported = client.get(prefix + "/export").json()
            imported = client.post("/api/soc2/import", json=exported)
            assert imported.status_code == 201, imported.text
            state = imported.json()
            state = act(state, "resolve", value="Melee", choice_id=state["state"]["pending"]["id"])
            assert "10+" in state["scene"]["step"][1]
            state = act(state, "roll_step")
            assert state["state"]["log"][-1]["target"] == 10 and not remaining
            state = act(state, "acknowledge")
            assert state["state"]["age"] == 18
            assert client.post(prefix + "/actions", json={
                "action_id": str(uuid4()), "revision": 0, "action": {"kind": "event"},
            }).status_code == 409
    finally:
        app.dependency_overrides.clear()


@pytest.mark.parametrize("faces,terminal", [((3, 3), False), ((1, 1), True)])
def test_human_aging_crisis_requires_acknowledgment_and_cannot_resume_career(faces, terminal):
    state = ready(CAREERS[0])
    state.characteristics.update(STR=1, DEX=1, END=2)
    state.terms = [rules.Term(number=n, start_age=10 + 4*n, end_age=14 + 4*n)
                   for n in range(1, 5)]
    state.age = 30
    rules.open_scene(state, "aging")
    rules.enqueue(state, rules.effect("aging_roll"))
    command(state, "roll_step", faces=(1, 1))
    assert state.characteristics["STR"] == state.characteristics["DEX"] == 0
    assert "STR, DEX" in presentation.scene_view(state)["step"][1]
    command(state, "roll_step", faces=faces)
    assert (state.phase == "dead") is terminal
    command(state, "acknowledge")
    if terminal:
        assert rules.selections(state) == {}
    else:
        assert state.characteristics["STR"] == state.characteristics["DEX"] == 1
        assert state.forced and rules.selections(state) == {"retire": []}
    with pytest.raises(ValueError):
        command(state, "continue")
