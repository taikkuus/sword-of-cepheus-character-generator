"""Independent source expectations and end-to-end journal regressions.

The values below were checked against the 2024 core, printed pp. 37–48,
53, 57, and 285–287. These are mechanical facts, not source prose.
"""
from collections import deque
from itertools import product
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app import soc2 as api
from app.engine import soc2 as rules
from tests.fantasy_dev import app
from tests.test_soc2_human import command, ready, start_event


# Entry, martial classification, training rows, cash rows, materials,
# package change (GP/SP/CP), and package contents including counts where listed.
# The martial classifications use the documented condensed guide p. 6 ruling.
CAREER_SOURCE = {
    "barbarian": (
        {}, True, "Animals/Melee/Archery/Riding/Athletics/Survival",
        "Survival/Sneak/Battle/Watercraft/Scout/Melee",
        "Craft/Healing/Leadership/Liaison/Streetwise/Religion",
        [10, 20, 30, 50, 100, 150], "Weapon/Armor/+1 END/Retainer/Hound/Mount", (5, 0, 0),
        "Hide or fur armor/Battle axe/Short bow/20 arrows/Backpack/Bedroll",
    ),
    "commoner": (
        {}, False, "Animals/Riding/Craft/Streetwise/Athletics/Carousing",
        "Steward/Liaison/Carousing/Craft/Watercraft/Jack o’ Trades",
        "Religion/Healing/Leadership/Liaison/Govern/Animals",
        [10, 10, 20, 50, 100, 200], "+1 STR/Hound/Ally/Weapon/Mount/Freehold", (3, 8, 0),
        "6 torches/Dagger/Knuckle duster/Hide armor/Sling/20 sling bullets",
    ),
    "noble": (
        {"SOC": 10}, True, "Riding/Carousing/Govern/Leadership/Melee/Archery",
        "Govern/Animals/Liaison/Watercraft/Deception/Carousing",
        "Healing/Battle/Insight/Artillery/Natural Philosophy/Religion",
        [100, 200, 400, 600, 600, 1000], "Ally/Weapon/Steed/Hound/Retainer/Holding", (81, 0, 0),
        "Saber/Plate armor/Small shield/Riding saddle/4 saddlebags/Lance/2 hunting dogs/Light war horse/Wineskin with rare wine/Tent",
    ),
    "pirate": (
        {}, True, "Streetwise/Watercraft/Archery/Melee/Carousing/Athletics",
        "Craft/Scout/Deception/Artillery/Sneak/Watercraft",
        "Battle/Insight/Jack o’ Trades/Healing/Govern/Natural Philosophy",
        [20, 50, 100, 200, 400, 500], "Weapon/Armor/+1 INT/+1 DEX/Ally/Ship", (10, 9, 0),
        "Leather armor/Cutlass/Grappling hook/100 m rope/Dagger/Crossbow/20 bolts/Bedroll/Crowbar/6 torches/Wineskin with rare wine",
    ),
    "priest": (
        {}, False, "Religion/Liaison/Leadership/Govern/Streetwise/Steward",
        "Religion/Survival/Craft/Alchemy/Animals/Riding",
        "Leadership/Deception/Natural Philosophy/Healing/Insight/Sorcery",
        [10, 10, 20, 50, 50, 100], "Holy Symbol/+1 INT/Mount/+1 SOC/Magic Item/Holding", (1, 0, 0),
        "Simple holy symbol/Lantern/Common oil/Flint and steel/Staff",
    ),
    "rogue": (
        {}, True, "Streetwise/Craft/Carousing/Deception/Sneak/Scout",
        "Archery/Liaison/Melee/Riding/Sneak/Deception",
        "Survival/Govern/Jack o’ Trades/Healing/Insight/Battle",
        [20, 20, 100, 200, 400, 1000], "Thieves’ Tools/+1 INT/Weapon/Ally/Ally/Magic Item", (7, 0, 0),
        "Leather armor/Dagger/Short bow/20 arrows/Thieves’ tools/Lute/Wineskin with rare wine",
    ),
    "sailor": (
        {}, True, "Craft/Watercraft/Archery/Steward/Melee/Survival",
        "Jack o’ Trades/Craft/Liaison/Artillery/Carousing/Athletics",
        "Govern/Leadership/Religion/Healing/Natural Philosophy/Battle",
        [10, 50, 50, 100, 100, 200], "Weapon/+1 INT/+1 EDU/Ally/+1 SOC/Ship", (10, 0, 0),
        "Dagger/Crowbar/Wineskin with rare wine/Cutlass/Leather armor",
    ),
    "scholar": (
        {"EDU": 8}, False, "Govern/Craft/Healing/Liaison/Insight/Natural Philosophy",
        "Alchemy/Govern/Healing/Natural Philosophy/Healing/Carousing",
        "Religion/Alchemy/Artifice/Battle/Jack o’ Trades/Natural Philosophy",
        [10, 50, 50, 100, 100, 200], "+2 EDU/Ally/Instrument/Holding/+1 SOC/Magic Item", (3, 0, 0),
        "7 days of standard rations/Lantern/Common oil/Flint and steel/Healer’s kit/2 bottles of black ink/Dagger",
    ),
    "shaman": (
        {"END": 8}, False, "Religion/Sorcery/Survival/Alchemy/Healing/Animals",
        "Archery/Deception/Scout/Riding/Liaison/Leadership",
        "Healing/Craft/Alchemy/Artifice/Jack o’ Trades/Melee",
        [10, 10, 20, 20, 50, 100], "Weapon/Spell/Spell/Mount/Magic Item/Hound", (0, 0, 0),
        "Fur armor/Staff/Simple holy symbol/Bedroll/Backpack",
    ),
    "soldier": (
        {}, True, "Athletics/Archery/Artillery/Melee/Scout/Riding",
        "Craft/Carousing/Sneak/Liaison/Survival/Battle",
        "Healing/Govern/Jack o’ Trades/Leadership/Leadership/Steward",
        [10, 50, 50, 100, 100, 200], "Weapon/Hound/Armor/Mount/Steed/+1 SOC", (1, 0, 0),
        "Scale armor/Short sword/Spear/Small shield/Wineskin with rare wine",
    ),
    "sorcerer": (
        {"INT": 8}, False, "Natural Philosophy/Alchemy/Deception/Insight/Artifice/Sorcery",
        "Religion/Streetwise/Craft/Healing/Liaison/Sneak",
        "Alchemy/Religion/Leadership/Jack o’ Trades/Healing/Natural Philosophy",
        [20, 50, 50, 100, 200, 300], "+1 EDU/Spell/Familiar/Spell/Spell/Magic Item", (10, 0, 0),
        "Dagger/Spell codex/Common oil/Flask of acid/Steel mirror",
    ),
    "vagabond": (
        {}, False, "Survival/Streetwise/Melee/Deception/Sneak/Scout",
        "Liaison/Craft/Jack o’ Trades/Animals/Athletics/Riding",
        "Watercraft/Insight/Leadership/Govern/Healing/Natural Philosophy",
        [10, 20, 30, 30, 100, 200], "Weapon/Hound/Ally/Weapon/Ally/Mount", (9, 0, 98),
        "Dagger/Bedroll/Cudgel/Hide armor/Coarse bread",
    ),
}
CAREERS = {career.id: career for career in rules.HUMAN_RULES.careers}


@pytest.mark.parametrize("name", CAREER_SOURCE)
def test_printed_career_tables_and_package(name):
    entry, martial, service, specialist, advanced, gold, materials, coins, package = CAREER_SOURCE[name]
    career = CAREERS[name]
    assert career.prerequisites == entry
    assert career.martial is martial
    assert career.service == service.split("/")
    assert career.specialist == specialist.split("/")
    assert career.advanced == advanced.split("/")
    assert career.gold == gold
    assert career.materials == materials.split("/")
    assert (career.package_gold, career.package_silver, career.package_copper) == coins
    assert career.package_items == package.split("/")
    state = ready(career)
    start_event(state, 2)
    command(state, "roll_step", faces=(4, 5))
    log = next(item for item in state.log if item.text == "Injury check")
    assert log.target == 8 and log.modifier == -(1 if martial else 0)


FAMILIARS = [
    "Bat", "Cat", "Hawk", "Miniature dragon", "Monkey", "Owl",
    "Rat", "Raven", "Snake", "Spider", "Toad", "Weasel",
]
POTIONS = [
    "Arachnotrophia", "Berserker!", "Bug Bomb", "Choking Vial", "Clay of Molding", "Draught of Invisibility",
    "Ironwood Bark", "Mutagen Potion", "Oil of Sharpness", "Potion of Comprehension", "Potion of Love", "Potion of the Rat",
    "Potion of Respite", "Purification Potion", "Song of the Sea", "Star Dust", "Truth Serum", "The Wolf Inside You",
]


@pytest.mark.parametrize("group,face", list(product(range(1, 7), repeat=2)))
def test_printed_familiar_and_potion_result_for_every_dice_pair(group, face):
    state = ready(CAREERS["sorcerer"])
    start_event(state, 10)
    command(state, "roll_step", faces=(group, face))
    assert state.assets[-1].label == "Potion: " + POTIONS[6 * ((group - 1) // 2) + face - 1]
    command(state, "acknowledge")
    command(state, "retire")
    command(state, "material", faces=(3,))
    command(state, "roll_step", faces=(group, face))
    assert state.assets[-1].label == "Familiar: " + FAMILIARS[6 * (group >= 4) + face - 1]


@pytest.mark.parametrize("check_faces,expected_soc", [((6, 6), 11), ((1, 1), 9)])
def test_noble_accepts_duel_and_applies_soc_injury_and_skill(check_faces, expected_soc):
    state = ready(CAREERS["noble"])
    start_event(state, 5)
    command(state, "resolve", "Accept")
    command(state, "roll_step", faces=check_faces)
    if expected_soc == 9:
        command(state, "roll_step", faces=(2, 2))
        assert any(asset.label == "Physical injury" for asset in state.assets)
        assert state.characteristics["END"] == 7
    else:
        assert state.characteristics["END"] == 8 and not state.assets
    command(state, "resolve", "Battle")
    assert state.characteristics["SOC"] == expected_soc
    assert state.skills["Battle"] == 1 and state.balance == 2


@pytest.mark.parametrize("stake", [0, 1, 2, 3, 4, 5])
@pytest.mark.parametrize("raw", [(1, 1), (6, 6)])
def test_rogue_wager_rounds_down_and_respects_balance(stake, raw):
    state = ready(CAREERS["rogue"])
    rules.ledger(state, "Carried benefits", 3)
    start_event(state, 9)
    assert len(state.pending.options) == 6
    command(state, "resolve", f"Wager {stake} benefit(s)" if stake else "Do not wager")
    if stake:
        command(state, "roll_step", faces=raw)
    assert state.balance == 5 + (0 if not stake else max(1, stake // 2) if raw[0] == 6 else -stake)
    assert state.skills["Carousing"] >= 1


@pytest.mark.parametrize("career,total,key", [
    ("pirate", 11, "Sorcery"), ("priest", 3, "Sorcery"), ("scholar", 11, "Sorcery"),
    ("priest", 3, "Natural Philosophy"), ("scholar", 11, "Artifice"),
])
def test_event_magic_grants_are_not_limited_by_training_table(career, total, key):
    state = ready(CAREERS[career])
    start_event(state, total)
    if career == "priest":
        command(state, "roll_step", faces=(6, 6))
    previous = state.skills.get(key, 0)
    command(state, "resolve", key)
    assert state.skills[key] == previous + 1


@pytest.mark.parametrize("career,face,label,limit", [
    ("noble", 3, "Steed", 150), ("barbarian", 1, "Weapon", 60),
    ("barbarian", 2, "Armor", 60), ("barbarian", 6, "Mount", 60),
])
def test_retirement_allowances_combine_without_extra_cost(career, face, label, limit):
    state = ready(CAREERS[career])
    start_event(state, 12)
    command(state, "acknowledge")
    command(state, "retire")
    initial = state.balance
    for _ in range(2):
        command(state, "material", faces=(face,))
        command(state, "acknowledge")
    assets = [item for item in state.assets if item.label == f"{label} budget (GP)"]
    assert len(assets) == 1 and assets[0].count == 2 * limit
    assert state.balance == initial - 2


class JournalGame:
    def __init__(self, client, dice, *, rolled=False, cap=False, options=None, name="Audit character", species=None):
        self.client = client
        self.dice = dice
        response = client.post("/api/soc2/characters", json={
            "name": name, **({"species": species} if species is not None else {}), "options": {
                "generation": "rolled" if rolled else "fixed", "cap_three": cap, **(options or {}),
            },
        })
        assert response.status_code == 201, response.text
        self.view = response.json()

    @property
    def url(self):
        return f'/api/soc2/characters/{self.view["id"]}'

    @property
    def state(self):
        return self.view["state"]

    def act(self, kind, *, faces=(), **fields):
        assert not self.dice
        self.dice.extend(faces)
        if kind == "resolve":
            fields.setdefault("choice_id", self.state["pending"]["id"])
        message = self.message(kind, **fields)
        response = self.client.post(self.url + "/actions", json=message)
        assert response.status_code == 200, response.text
        self.view = response.json()
        assert not self.dice
        assert self.client.post(self.url + "/actions", json=message).json() == self.view
        assert not self.dice

    def message(self, kind, **fields):
        return {"revision": self.view["revision"], "action_id": str(uuid4()),
                "action": {"kind": kind, **fields}}

    def reject(self, kind, *, status=422, **fields):
        before = self.client.get(self.url + "/export").json()
        response = self.client.post(self.url + "/actions", json=self.message(kind, **fields))
        assert response.status_code == status, response.text
        assert self.client.get(self.url + "/export").json() == before
        assert not self.dice

    def resume(self):
        assert self.client.get(self.url).json() == self.view
        source = self.client.get(self.url + "/export").json()
        response = self.client.post("/api/soc2/import", json=source)
        assert response.status_code == 201, response.text
        imported = response.json()
        assert imported["id"] != self.view["id"]
        assert imported["state"] == self.state
        self.view = imported
        assert self.client.get(self.url + "/export").json() == {**source, "id": self.view["id"]}
        assert not self.dice

    def setup(self, career, service, scores=(5, 6, 7, 8, 9, 10)):
        self.act("assign", scores=list(scores))
        self.act("background", value="Peasantry: Athletics")
        self.act("enter", value=career)
        self.act("service", value=service)

    def train(self, *skills):
        for value in skills:
            self.act("train", value=value)
        assert self.state["phase"] == "event"


@pytest.fixture
def journal_api(tmp_path):
    dice = deque()

    def die(sides):
        assert dice, "Unexpected fresh dice draw"
        result = dice.popleft()
        assert 1 <= result <= sides
        return result

    app.dependency_overrides[api.save_root] = lambda: tmp_path
    app.dependency_overrides[api.get_die] = lambda: die
    try:
        with TestClient(app) as client:
            yield client, dice
    finally:
        app.dependency_overrides.pop(api.save_root, None)
        app.dependency_overrides.pop(api.get_die, None)
        app.dependency_overrides.pop(api.get_rules_version, None)


@pytest.mark.parametrize("profile,adjusts_end", [("barbarian-1", True), ("human-2", False), ("human-3", True)])
def test_barbarian_endurance_benefit_and_original_replays(journal_api, profile, adjusts_end):
    app.dependency_overrides[api.get_rules_version] = lambda: profile
    game = JournalGame(*journal_api)
    game.setup("Barbarian", "Melee")
    game.train("Survival", "Animals")
    game.act("event", faces=(4, 4))
    game.act("acknowledge")
    game.act("retire")
    game.act("material", faces=(3,))
    assert game.state["characteristics"]["END"] == 7 + adjusts_end
    assert game.view["derived"]["stamina"] == 8 + adjusts_end
    assert game.view["derived"]["lifeblood"] == 16 + 2 * adjusts_end
    assert any(asset["label"] == "Endurance" for asset in game.state["assets"]) is not adjusts_end
    assert game.view["derived"]["career_materials"]["barbarian"][2] == (
        "+1 END" if profile == "human-3" else "Endurance"
    )
    game.resume()
    game.act("acknowledge")
    assert game.view["data_version"] == profile
    assert game.view["derived"]["benefits"] == 1


def test_shaman_event_and_retirement_spell_choices_survive_replay(journal_api):
    game = JournalGame(*journal_api)
    game.setup("Shaman", "Sorcery", scores=(5, 6, 9, 8, 7, 10))
    game.train("Healing", "Animals")
    game.act("event", faces=(3, 3))
    game.resume()
    game.act("resolve", value="Religion")
    game.resume()
    game.act("roll_step", faces=(6, 6))
    assert game.state["thematic_spells"] == game.state["spell_rewards"] == 1
    game.act("acknowledge")
    game.act("retire")
    for face in [2, 3]:
        game.act("material", faces=(face,))
        game.resume()
        game.act("acknowledge")
    assert game.view["derived"]["spell_allowance"] == 5
    game.act("trait", value="Battlemage")
    game.reject("finalize")
    game.reject("spell", value="Not a valid spell")
    game.act("spell", value="Call the Pride of the Savannah")
    game.resume()
    game.reject("spell", value="Call the Pride of the Savannah")
    for spell in ["Battle Zeal", "Exorcism", "Binding", "Tongues"]:
        game.act("spell", value=spell)
    game.reject("spell", value="Scrying")
    game.act("finalize")
    game.resume()
    assert len(game.state["known_spells"]) == 5
    assert sum(asset["label"] == "Standard human language" for asset in game.state["assets"]) == 1


def test_sorcerer_repeated_familiars_and_independent_codex_from_full_journal(journal_api):
    game = JournalGame(*journal_api, cap=True)
    game.setup("Sorcerer", "Sorcery")
    game.train("Sorcery", "Healing")
    for term in range(1, 4):
        if term > 1:
            game.act("continue")
            game.train(*(("Sorcery", "Craft") if term == 2 else ("Insight", "Religion")))
        game.act("event", faces=(2, 2))  # Adventure: +1 benefit either way.
        game.act("resolve", value="Sorcery")
        game.act("roll_step", faces=(6, 6))
        game.act("resolve", value="Riding")
        game.act("acknowledge")
    game.act("retire")
    assert game.view["derived"]["benefits"] == 7
    game.act("package")
    game.act("acknowledge")
    game.reject("package")
    assert game.view["derived"]["spell_allowance"] == 6
    assert any(asset["label"] == "Spell codex" for asset in game.state["assets"])
    game.act("material", faces=(3,))
    game.resume()
    game.act("roll_step", faces=(4, 1))
    game.resume()
    game.act("acknowledge")
    for _ in range(2):
        game.act("material", faces=(3,))
        assert game.view["actions"] == {"acknowledge": []}
        game.act("acknowledge")
    assert sum(asset["label"] == "Familiar: Rat" for asset in game.state["assets"]) == 1
    assert sum(asset["label"].startswith("Magic Item") for asset in game.state["assets"]) == 2
    for face in [2, 4, 5]:
        game.act("material", faces=(face,))
        game.act("acknowledge")
    assert game.view["derived"]["benefits"] == 0
    assert game.view["derived"]["spell_allowance"] == 9
    game.act("trait", value="Battlemage")
    game.resume()
    assert "Combat Healer" in game.view["actions"]["trait"]
    game.act("trait", value="Combat Healer")
    game.resume()


@pytest.mark.parametrize("survival", [(3, 3), (1, 1)])
def test_five_term_aging_crisis_and_terminal_state_replay(journal_api, survival):
    game = JournalGame(*journal_api, rolled=True)
    game.act("roll_stats", faces=(1, 1, 1, 1, 1, 1, 4, 4, 4, 5, 4, 6))
    game.setup("Barbarian", "Melee", scores=(2, 2, 2, 8, 9, 10))
    game.train("Survival", "Athletics")
    for term in range(1, 6):
        if term > 1:
            game.act("continue")
            game.train(*(("Survival", "Melee") if term < 4 else ("Survival",)))
        game.act("event", faces=(4, 4))
        game.act("acknowledge")
        if term >= 4:
            game.act("roll_step", faces=(1, 1))
        if term == 4:
            assert [game.state["characteristics"][key] for key in rules.PHYSICAL] == [1, 1, 1]
            game.act("acknowledge")
    game.resume()
    end_choice = next(label for label in game.view["actions"]["resolve"] if "END −2" in label)
    game.act("resolve", value=end_choice)
    game.resume()
    assert game.state["characteristics"]["END"] == 0
    assert "72.2%" in game.view["scene"]["step"][1]
    game.act("roll_step", faces=survival)
    game.resume()
    game.act("acknowledge")
    game.resume()
    game.reject("continue")
    game.reject("train", value="Melee")
    if sum(survival) >= 6:
        assert game.state["forced"] and game.view["actions"] == {"retire": []}
        assert [game.state["characteristics"][key] for key in rules.PHYSICAL] == [1, 1, 1]
        game.act("retire")
    else:
        assert game.state["phase"] == "dead" and game.view["actions"] == {}
        assert game.state["age"] == 34 and game.view["derived"]["benefits"] == 6
        for kind in ["retire", "gold", "material", "package", "finalize"]:
            game.reject(kind)


def test_insufficient_skill_budget_adjusts_final_spell_allowance():
    state = ready(CAREERS["sorcerer"])
    start_event(state, 12)
    command(state, "acknowledge")
    command(state, "retire")
    command(state, "gold", faces=(1,))
    command(state, "acknowledge")
    command(state, "gold", faces=(1,))
    command(state, "acknowledge")
    # Model a late-term character with aging-reduced mental scores.
    state.characteristics.update(INT=3, EDU=3)
    state.skills = {"Sorcery": 3, "Athletics": 2, "Healing": 2}
    assert set(rules.selections(state)) == {"reduce"}
    command(state, "reduce", "Sorcery")
    assert state.skill_total == state.skill_budget == 6
    assert state.spell_allowance == 4 and state.stamina == 10
    command(state, "trait", "Combat Healer")
    assert set(rules.selections(state)) == {"spell"}


def test_nested_hinterlands_city_unusual_and_two_injuries_resume(journal_api):
    game = JournalGame(*journal_api)
    game.setup("Barbarian", "Melee")
    game.train("Survival", "Animals")
    game.act("event", faces=(3, 4))
    game.act("resolve", value="Hinterlands")
    game.act("roll_step", faces=(3, 3))  # Hinterlands 6 -> City.
    game.act("roll_step", faces=(6, 6))  # City 12 -> Unusual.
    game.resume()
    game.act("roll_step", faces=(2, 3))  # Unusual 5 -> END check.
    game.act("roll_step", faces=(1, 1))
    game.act("roll_step", faces=(4, 4))  # Martial DM -1; Effect -1.
    assert set(game.view["actions"]["resolve"]) == {"STR", "DEX", "END"}
    game.resume()
    game.act("resolve", value="STR")
    game.act("roll_step", faces=(4, 4))
    game.resume()
    game.act("resolve", value="DEX")
    assert game.state["characteristics"]["STR"] == 3
    assert game.state["characteristics"]["DEX"] == 4
    assert [scene["table"] for scene in game.view["scene"]["events"]] == [
        "Barbarian", "Hinterlands", "City", "Unusual",
    ]
    game.act("acknowledge")
    assert game.state["age"] == 18


def test_rogue_barrister_entitlement_awaits_referee_and_replays(journal_api):
    game = JournalGame(*journal_api)
    game.setup("Rogue", "Sneak")
    game.train("Archery", "Melee")
    game.act("event", faces=(1, 2))
    game.resume()
    game.act("resolve", value="Hire a barrister")
    game.act("acknowledge")
    assert game.view["derived"]["benefits"] == 2
    matching = [asset for asset in game.state["assets"] if asset["label"].startswith("Referee review: Barrister")]
    assert len(matching) == 1
    game.act("annotate", asset_id=matching[0]["id"], slot=1, value="Referee ruling",
             description="Fee and outcome to be set at the table.")
    game.resume()


@pytest.mark.parametrize("choice,faces,delta,enemy", [
    ("Report the theft", (), 1, True), ("Take a share", (6, 6), 1, False),
    ("Take a share", (1, 1), -1, True),
])
def test_sailor_thief_branches(choice, faces, delta, enemy):
    state = ready(CAREERS["sailor"])
    start_event(state, 6)
    command(state, "resolve", choice)
    if faces:
        command(state, "roll_step", faces=faces)
    assert state.balance == 2 + delta
    assert any(asset.label == "Enemy" for asset in state.assets) is enemy


@pytest.mark.parametrize("cap", [True, False])
def test_modern_seven_term_training_limit_and_education_unlock(journal_api, cap):
    game = JournalGame(*journal_api, cap=cap)
    game.setup("Barbarian", "Melee", scores=(5, 6, 9, 8, 7, 10))
    assert game.state["picks"] == 2 and "Religion" not in game.view["actions"]["train"]
    game.act("raise_stat", value="EDU")
    assert "Religion" in game.view["actions"]["train"]
    game.reject("raise_stat", value="EDU")
    game.act("train", value="Melee")
    for term, picks in enumerate([2, 2, 2, 1, 1, 1, 1], 1):
        if term > 1:
            game.act("continue")
            assert game.state["picks"] == picks
            while game.state["picks"]:
                skills = game.view["actions"]["train"]
                game.act("train", value="Melee" if "Melee" in skills else skills[0])
        game.act("event", faces=(4, 4))
        game.act("acknowledge")
        if term >= 4:
            game.act("roll_step", faces=(6, 6))
            game.act("acknowledge")
        assert game.state["age"] == 14 + 4 * term
    assert game.view["derived"]["benefits"] == 8
    assert game.state["skills"]["Melee"] == (3 if cap else 10)
    game.resume()
    game.reject("continue")


def test_setup_and_retirement_reject_changed_stale_and_invalid_commands(journal_api):
    game = JournalGame(*journal_api, rolled=True)
    game.act("roll_stats", faces=(2, 3, 3, 3, 3, 4, 4, 4, 4, 5, 5, 5))
    game.reject("assign", scores=[5] * 6)
    game.act("assign", scores=[5, 6, 7, 8, 9, 10])
    game.act("background", value="Peasantry: Animals")
    game.act("back_to_stats")
    game.reject("roll_stats")
    assert game.state["scores"] == [5, 6, 7, 8, 9, 10]
    assert game.state["skills"] == {}
    game.setup("Noble", "Melee")
    assert game.state["skills"]["Athletics"] == 1 and "Animals" not in game.state["skills"]
    game.train("Melee", "Riding")
    game.act("event", faces=(3, 3))
    game.act("resolve", value="Animals")
    game.act("acknowledge")
    game.act("retire")
    before = game.client.get(game.url + "/export").json()
    path = game.url + "/actions"
    stale = game.message("package")
    stale["revision"] -= 1
    assert game.client.post(path, json=stale).status_code == 409
    malformed = {**game.message("package"), "revision": "bad"}
    assert game.client.post(path, json=malformed).status_code == 422
    collision = {**game.message("package"), "action_id": before["journal"][-1]["command"]["action_id"]}
    assert game.client.post(path, json=collision).status_code == 409
    assert game.client.get(game.url + "/export").json() == before
    game.reject("gold", use_bonus=True)
    game.act("exchange", value="Sorcery")
    game.act("acknowledge")
    game.reject("exchange", value="Sorcery")
    game.act("material", faces=(6,))
    game.act("acknowledge")
    assert any(asset["label"].endswith("150 GP/season)") for asset in game.state["assets"])
    assert game.view["derived"]["benefits"] == 0
    game.reject("gold")
    game.resume()


def test_retirement_rolling_closes_exchanges_even_with_spendable_balance(journal_api):
    game = JournalGame(*journal_api)
    game.setup("Barbarian", "Melee")
    game.train("Survival", "Animals")
    game.act("event", faces=(6, 5))  # Treasure: +1.
    game.act("acknowledge")
    game.act("retire")
    game.act("gold", faces=(4,))
    game.act("acknowledge")
    game.resume()
    assert game.state["gold"] == 50 and game.view["derived"]["benefits"] == 2
    game.reject("exchange", value="Melee")
    game.act("package")
    game.act("acknowledge")
    game.reject("package")
    assert game.state["gold"] == 55 and game.view["derived"]["benefits"] == 1
