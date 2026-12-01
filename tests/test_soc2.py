"""Acceptance coverage for the handoff-driven Barbarian lifepath."""
from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app import soc2 as api
from app.engine import soc2 as rules
from app.main import app


def act(state, kind, value=None, faces=(), **kwargs):
    pending = state.pending
    action = rules.Action(kind=kind, value=value,
                          choice_id=pending.id if kind == "resolve" else None, **kwargs)
    die, remaining = api.replay_dice(list(faces))
    rules.advance(state, action, die)
    assert next(remaining, None) is None
    return state


def ready(scores=None):
    state = rules.begin("Asa", rules.Options())
    act(state, "assign", scores=scores or [5, 6, 7, 8, 9, 10])
    act(state, "background", "Peasantry: Athletics")
    act(state, "enter", "Barbarian")
    act(state, "service", "Melee")
    return state


def train(state):
    while state.phase == "train":
        act(state, "train", rules.selections(state)["train"][0])


def event(total, state=None, extra=()):
    state = state or ready()
    train(state)
    left = min(total - 1, 6)
    return act(state, "event", faces=(left, total - left, *extra))


def test_characteristics_background_training_edu_and_overlap():
    assert [rules.modifier(value) for value in (5, 6, 8, 9, 11, 12)] == [-1, 0, 0, 1, 1, 2]
    state = rules.begin("Asa", rules.Options())
    with pytest.raises(ValueError, match="exactly once"):
        act(state, "assign", scores=[5, 5, 7, 8, 9, 10])
    act(state, "assign", scores=[10, 9, 8, 7, 6, 5])
    act(state, "background", "Peasantry: Athletics")
    assert state.skills == {"Athletics": 1}
    act(state, "enter", "Barbarian")
    assert state.skills["Athletics"] == 1 and state.skills["Animals"] == 0
    assert "Athletics" not in rules.selections(state)["service"]
    act(state, "service", "Melee")
    assert state.picks == 2
    assert "Healing" not in rules.selections(state)["train"]
    act(state, "raise_stat", "EDU")
    assert "raise_stat" not in rules.selections(state)
    act(state, "train", "Melee")
    assert state.phase == "event" and state.skills["Melee"] == 2
    state = ready([10, 9, 7, 6, 8, 5])
    assert "Healing" in rules.selections(state)["train"]
    act(state, "train", "Melee")
    with pytest.raises(ValueError):
        act(state, "train", "Melee")


def test_optional_rolls_record_individual_faces():
    state = rules.begin("Asa", rules.Options(generation="rolled"))
    act(state, "roll_stats", faces=(1, 2, 3, 4, 5, 6, 1, 1, 2, 2, 6, 6))
    assert state.scores == [3, 7, 11, 2, 4, 12]
    act(state, "assign", scores=[12, 11, 7, 4, 3, 2])


@pytest.mark.parametrize("total,extra", [
    (2, (4, 5, 2)), (3, ()), (4, (6, 6)), (5, (6, 6)), (6, ()), (7, ()),
    (8, ()), (9, ()), (10, (6, 6)), (11, ()), (12, ()),
])
def test_all_barbarian_rows(total, extra):
    state = event(total, extra=extra)
    assert next(row for row in state.log if row.text == "Barbarian table").total == total
    for _ in range(3):
        if state.phase != "resolve":
            break
        faces = (3, 4) if total == 7 else ()
        act(state, "resolve", next(iter(state.pending.options)), faces=faces)
    assert state.phase == "continue" and state.age == 18 and len(state.terms) == 1


@pytest.mark.parametrize("passed,faces", [(True, (6, 6)), (False, (1, 1, 4, 4))])
def test_heroism_once_on_both_branches(passed, faces):
    state = event(10, extra=faces)
    assert state.balance == 3
    assert sum(row.delta == 1 and row.reason == "Event adjustment" for row in state.ledger) == 1
    assert any(asset.label == "Ally" for asset in state.assets) is passed
    if not passed:
        assert state.phase == "resolve"
        act(state, "resolve", "STR")
        assert state.characteristics["STR"] == 3
    assert state.age == 18


def test_nested_untrained_check_and_double_injury():
    state = event(7)
    act(state, "resolve", "City", faces=(2, 2, 4, 4))
    result = next(entry for entry in state.log if entry.text == "Healing check")
    assert result.modifier == 0 and result.success and state.age == 18
    state = event(7)
    act(state, "resolve", "Village", faces=(6, 6, 2, 3, 1, 1, 4, 4))
    assert state.phase == "resolve"
    act(state, "resolve", "STR", faces=(4, 4))
    act(state, "resolve", "DEX")
    assert state.age == 18 and state.characteristics["STR"] == 3 and state.characteristics["DEX"] == 4
    assert sum(entry.text == "Injury check" for entry in state.log) == 2


def test_term_counts_age_and_benefits():
    state = ready()
    for number, picks in enumerate((2, 2, 2, 1, 1, 1, 1), 1):
        assert state.picks == picks
        event(8, state, (6, 6) if number >= 4 else ())
        assert state.age == 14 + 4 * number
        assert len(state.terms) == number and state.balance == number + 1
        assert sum(entry.text == "Aging" for entry in state.log) == max(0, number - 3)
        if number < 7:
            act(state, "continue")
    assert "continue" not in rules.selections(state)
    act(state, "retire")
    for _ in range(4):
        act(state, "gold", faces=(1,))
    act(state, "exchange", "Athletics")
    with pytest.raises(ValueError):
        act(state, "exchange", "Athletics")
    act(state, "material", faces=(1,))
    act(state, "material", faces=(1,))
    assert [(asset.label, asset.count) for asset in state.assets if "budget" in asset.label] == [
        ("Weapon budget (GP)", 120)
    ]
    act(state, "package")
    assert state.balance == 0 and state.package and state.gold == 45
    assert state.stamina == state.characteristics["END"] + state.skills["Athletics"]


@pytest.mark.parametrize("result,physical,mental", [
    (1, 0, 0), (0, 1, 0), (-1, 2, 0), (-2, 3, 0),
    (-3, 4, 0), (-4, 5, 0), (-5, 6, 0), (-6, 6, 1),
])
def test_aging_table(result, physical, mental):
    state = ready()
    state.event_stage = "aging"
    before = dict(state.characteristics)
    rules.aging(state, result)
    if state.pending:
        act(state, "resolve", next(iter(state.pending.options)))
    else:
        rules.settle(state, lambda _: pytest.fail("Unexpected aging roll"))
    assert sum(before[key] - state.characteristics[key] for key in rules.PHYSICAL) == physical
    assert sum(before[key] - state.characteristics[key] for key in rules.MENTAL) == mental


@pytest.mark.parametrize("faces,phase,score", [((3, 3), "benefits", 1), ((1, 1), "dead", 0)])
def test_aging_crisis_retires_or_kills(faces, phase, score):
    state = ready()
    state.characteristics.update(STR=1, DEX=1, END=1)
    state.event_stage = "aging"
    rules.aging(state, -2)
    die, _ = api.replay_dice(list(faces))
    rules.settle(state, die)
    assert state.phase == phase and state.forced
    assert [state.characteristics[key] for key in rules.PHYSICAL] == [score] * 3


def test_forced_retirement_and_no_fresh_benefit():
    state = event(7)
    act(state, "resolve", "City", faces=(3, 3))
    assert state.phase == "traits" and state.balance == 0 and state.forced and state.age == 18


def test_final_skill_reductions_trait_requirements_and_derived_values():
    state = event(8)
    act(state, "retire")
    act(state, "package")
    act(state, "exchange", "Athletics")
    state.skills["Battle"] = state.skill_budget
    assert set(rules.selections(state)) == {"reduce"}
    while "reduce" in rules.selections(state):
        act(state, "reduce", "Battle")
    with pytest.raises(ValueError):
        act(state, "trait", "Battlemage")
    act(state, "trait", "Backstab")
    act(state, "finalize")
    assert state.phase == "done"
    assert state.stamina == state.characteristics["END"] + 2


@pytest.fixture
def client(tmp_path):
    faces = []
    requests = []

    def die(sides):
        requests.append(sides)
        assert faces
        return faces.pop(0)

    app.dependency_overrides[api.save_root] = lambda: tmp_path
    app.dependency_overrides[api.get_die] = lambda: die
    try:
        with TestClient(app) as tester:
            yield tester, faces, requests
    finally:
        app.dependency_overrides.clear()


def send(client, char, kind, *, expected=200, **kwargs):
    command = dict(action_id=str(uuid4()), revision=char["revision"], action=dict(kind=kind, **kwargs))
    response = client.post(f'/api/soc2/characters/{char["id"]}/actions', json=command)
    assert response.status_code == expected, response.text
    return response.json(), command


def roundtrip(client, char):
    source = client.get(f'/api/soc2/characters/{char["id"]}/export').json()
    restored = client.post("/api/soc2/import", json=source)
    assert restored.status_code == 201, restored.text
    restored = restored.json()
    assert restored["state"] == char["state"] and restored["id"] != char["id"]
    assert client.get(f'/api/soc2/characters/{restored["id"]}').json() == restored
    return restored


def test_api_resume_retry_nested_injury_aging_and_material(client):
    tester, faces, requests = client
    char = tester.post("/api/soc2/characters", json={"name": "Asa"}).json()
    for kind, args in [
        ("assign", {"scores": [5, 6, 7, 8, 9, 10]}),
        ("background", {"value": "Peasantry: Athletics"}),
        ("enter", {"value": "Barbarian"}), ("service", {"value": "Melee"}),
    ]:
        char, _ = send(tester, char, kind, **args)
    char = roundtrip(tester, char)
    for _ in range(2):
        char, _ = send(tester, char, "train", value="Animals")
    faces.extend((3, 4))
    char, command = send(tester, char, "event")
    path = f'/api/soc2/characters/{char["id"]}/actions'
    assert tester.post(path, json=command).json() == char
    assert len(requests) == 2 and not faces
    send(tester, char, "event", expected=422)
    char = roundtrip(tester, char)
    faces.extend((1, 1, 4, 4))
    char, _ = send(tester, char, "resolve", choice_id=char["state"]["pending"]["id"], value="City")
    char = roundtrip(tester, char)
    char, _ = send(tester, char, "resolve", choice_id=char["state"]["pending"]["id"], value="STR")
    for number in (2, 3, 4):
        char, _ = send(tester, char, "continue")
        for _ in range(char["state"]["picks"]):
            char, _ = send(tester, char, "train", value="Riding")
        faces.extend((4, 4, 2, 2) if number == 4 else (4, 4))
        char, _ = send(tester, char, "event")
    assert char["state"]["age"] == 30 and char["state"]["phase"] == "resolve"
    char = roundtrip(tester, char)
    char, _ = send(tester, char, "resolve", choice_id=char["state"]["pending"]["id"], value="DEX −1")
    char, _ = send(tester, char, "retire")
    faces.append(5)
    char, _ = send(tester, char, "material")
    char = roundtrip(tester, char)
    char, _ = send(tester, char, "resolve", choice_id=char["state"]["pending"]["id"], value="War dog")
    assert char["state"]["assets"][-1]["label"] == "War dog" and not faces

    bad = tester.get(f'/api/soc2/characters/{char["id"]}/export').json()
    bad["state"]["age"] += 4
    assert tester.post("/api/soc2/import", json=bad).status_code == 422
    assert tester.post("/api/soc2/import", json={"age": 18}).status_code == 422


def test_parallel_revision_conflict(client):
    tester, _, requests = client
    character = tester.post("/api/soc2/characters", json={"name": "Asa"}).json()
    url = f'/api/soc2/characters/{character["id"]}/actions'
    command = {"revision": 0, "action": {"kind": "assign", "scores": [5, 6, 7, 8, 9, 10]}}

    def post(_):
        return tester.post(url, json={**command, "action_id": str(uuid4())}).status_code

    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(post, range(2))) == [200, 409]
    assert not requests


@pytest.mark.parametrize("table", ["Hinterlands", "Village", "City", "Unusual"])
@pytest.mark.parametrize("total", range(2, 13))
def test_shared_tables_settle_every_row(table, total):
    state = ready()
    train(state)
    state.event_stage = "event"
    left = min(total - 1, 6)
    scripted = iter((left, total - left))
    rules.table_roll(state, table, lambda _: next(scripted))
    # Use maximum die faces for follow-up checks. Branch-specific tests supply exact faces.
    rules.settle(state, lambda sides: sides)
    choices = 0
    while state.pending:
        option = next(iter(state.pending.options))
        rules.advance(state, rules.Action(kind="resolve", value=option, choice_id=state.pending.id),
                      lambda sides: sides)
        choices += 1
        assert choices <= 4
    assert state.age == 18 and len(state.terms) == 1 and state.balance >= 0
    assert state.phase in {"continue", "traits", "benefits"}


@pytest.mark.parametrize("result,faces,expected", [
    (-6, (1, 2, 3), "Eye lost"),
    (-5, (2, 2), "Physical injury"),
    (-2, (3, 4), "Physical injury"),
    (-1, (4, 4), "Physical injury"),
    (0, (4, 5, 5), "Teeth lost"),
    (1, (5, 5), "Visible scars"),
    (5, (6, 6), "Visible scars"),
    (6, (6, 6), None),
])
def test_injury_effect_ranges(result, faces, expected):
    state = ready()
    state.characteristics["END"] = 12 if result == 5 else 15 if result == 6 else 7
    die, remaining = api.replay_dice(list(faces))
    rules.injury(state, die)
    assert next(remaining, None) is None
    assert state.log[0].term == 0
    check = next(entry for entry in state.log if entry.text == "Injury check")
    assert check.total - 8 == result
    assert (state.assets[-1].label if state.assets else None) == expected
    assert bool(state.pending) == (result == -1)


def test_event_overflow_redirect_and_optional_cap():
    state = ready()
    act(state, "train", "Survival")
    act(state, "train", "Survival")
    event(5, state, (6, 6))
    assert "Survival" not in state.pending.options
    act(state, "resolve", "Athletics")
    assert state.skills["Survival"] == 2 and state.skills["Athletics"] == 2
    state.options.cap_three = True
    state.skills["Melee"] = 3
    act(state, "continue")
    assert "Melee" not in rules.selections(state)["train"]


def test_armor_budget_stacks_and_event_gold_is_not_a_benefit():
    state = event(7)
    act(state, "resolve", "City", faces=(4, 5, 3))
    assert state.gold == 30 and state.balance == 2
    act(state, "retire")
    act(state, "material", faces=(2,))
    act(state, "material", faces=(2,))
    assert [(row.label, row.count) for row in state.assets] == [("Armor budget (GP)", 120)]


def test_reduction_can_keep_level_zero_and_revalidate_traits():
    state = event(8)
    act(state, "retire")
    act(state, "package")
    act(state, "exchange", "Healing")
    state.skills["Battle"] = state.skill_budget - state.skill_total + 1
    act(state, "reduce", "Healing")
    assert state.skills["Healing"] == 0
    assert "Combat Healer" not in rules.selections(state)["trait"]
