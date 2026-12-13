"""Deterministic worker paths compared with the same rules on native Python."""
import json
from time import perf_counter
from uuid import UUID

from app import soc2_service as service
from app.soc2_worker import action_die


def normalized(packet):
    return json.loads(json.dumps(packet))


class Lifepath:
    def __init__(self, request, metrics, species=None, **options):
        self.request = request
        self.metrics = metrics
        body = {"name": f"Browser {species or 'historical'}", "species": species, "options": options}
        self.packet = self.timed("create", "characters", body)
        expected = service.process("characters", body)
        self.compare_imported(self.packet, expected)

    @staticmethod
    def compare_imported(actual, expected):
        key = actual["save"]["id"]
        expected["save"]["id"] = key
        assert actual == normalized(expected)

    @property
    def save(self):
        return self.packet["save"]

    @property
    def state(self):
        return self.save["state"]

    @property
    def view(self):
        return self.packet["presentation"]

    def timed(self, category, operation, body):
        before = perf_counter()
        result = self.request(operation, body)
        self.metrics.setdefault(category, []).append((perf_counter() - before) * 1000)
        return result

    def act(self, kind, *faces, **fields):
        if kind == "resolve":
            fields["choice_id"] = self.state["pending"]["id"]
        state = service.Save.model_validate(self.save)
        for index in range(1, 20000):
            command = {"revision": state.revision, "action_id": str(UUID(int=(state.revision + 1) * 65536 + index, version=4)),
                       "action": {"kind": kind, **fields}}
            parsed = service.Command.model_validate(command)
            die = action_die(state, parsed)
            if tuple(die(6) for _ in faces) == faces:
                break
        else:
            raise AssertionError("No matching deterministic dice")
        body = {"save": self.save, "command": command}
        expected = normalized(service.process("actions", body, dice_for=action_die))
        self.packet = self.timed("action", "actions", body)
        assert self.packet == expected, (kind, fields)
        if faces:
            assert self.save["journal"][-1]["dice"] == list(faces), self.save["journal"][-1]
        return body

    def replay(self):
        result = self.timed("replay", "resume", self.save)
        for section, entries in self.packet.items():
            assert result[section] == entries, {
                key: (expected, result[section].get(key)) for key, expected in entries.items()
                if result[section].get(key) != expected
            }

    def round_trip(self):
        imported = self.request("import", json.loads(json.dumps(self.save)))
        assert imported["save"]["id"] != self.save["id"]
        self.compare_imported(imported, json.loads(json.dumps(self.packet)))
        assert self.request("resume", imported["save"]) == imported


def terms(path):
    path.act("raise_stat", value="END")
    path.act("train", value="Archery")
    path.act("event", 3, 4)
    path.replay()
    path.act("resolve", value="Village")
    path.act("roll_step", 3, 4)
    path.act("acknowledge")


def benefits(path):
    path.act("retire")
    path.act("package")
    path.act("acknowledge")
    while "gold" in path.view["actions"]:
        path.act("gold", 1)
        path.act("acknowledge")


def exercise_paths(request):
    measures = {}
    for species, career in (("human", "Barbarian"), ("centaur", "Centaur"), ("revenant", "Barbarian")):
        options = {"generation": "rolled"} if species == "centaur" else {"generation": "points"}
        if species == "revenant":
            options["rank"] = True
        path = Lifepath(request, measures, species, **options)
        if species == "centaur":
            path.act("roll_species", 2, 5)
            path.act("roll_stats")
            scores = path.state["scores"]
            path.act("change_species", value="gnome")
            path.act("change_species", value="centaur")
            assert path.view["derived"]["species_adjustments"] == {"STR": 2, "END": 5, "DEX": -2}
        else:
            scores = [4, 5, 6, 8, 9, 10]
        path.act("assign", scores=scores)
        if species == "human":
            background = path.view["actions"]["background"][0]
            path.act("background", value=background)
        path.act("enter", value=career)
        path.act("service", value="Melee")
        terms(path)
        benefits(path)
        assert path.state["species_transformed"] == (species == "revenant")
        available = [name for name in path.view["actions"].get("trait", []) if name != "Spell"]
        if path.view["derived"]["trait_allowance"]:
            path.act("trait", value=available[0])
        path.act("finalize", *((4, 4) if species == "revenant" else ()))
        assert path.state["phase"] == "done"
        path.round_trip()

    path = Lifepath(request, measures, "dwarf", generation="points", switching=True,
                    nonhuman_human_careers=True, switch_penalty="old", campaign_packages=True)
    path.act("assign", scores=[4, 5, 6, 8, 9, 10])
    path.act("enter", value="Dwarf")
    path.act("service", value="Melee")
    path.act("train", value="Alchemy")
    path.act("train", value="Artifice")
    path.act("event", 6, 6)
    path.act("acknowledge")
    path.act("switch", value="Sorcerer")
    assert path.view["career_balances"] == {"dwarf": 1, "sorcerer": 1}
    path.act("switch_service", value="Insight")
    assert "Sorcery" not in path.view["actions"]["train"]
    path.act("train", value="Alchemy")
    path.act("train", value="Artifice")
    path.act("event", 2, 3)
    path.act("roll_step", 4, 4)
    path.act("acknowledge")
    path.act("retire")
    path.act("benefit_career", value="Sorcerer")
    path.act("material", 2)
    path.act("acknowledge")
    assert path.state["spell_rewards"] == 1
    while "gold" in path.view["actions"]:
        path.act("gold", 1)
        path.act("acknowledge")
    path.act("skip_campaign")
    spell = path.view["actions"]["spell"][0]
    path.act("spell_draft", spells=[spell])
    path.replay()
    path.act("spells_batch", spells=[spell])
    path.act("finalize")
    assert len(path.state["known_spells"]) == 1 and "Sorcery" not in path.state["skills"]
    path.round_trip()
    return measures
