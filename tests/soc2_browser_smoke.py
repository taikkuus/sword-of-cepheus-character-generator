"""Run with Playwright installed and CHROMIUM_PATH pointing to a local browser."""
import json
import os
import socket
import tempfile
import threading
import time
from pathlib import Path

import uvicorn
from playwright.sync_api import expect, sync_playwright

from app.main import app
from app.soc2 import get_die, save_root


def exercise(browser, base, viewport, directory):
    page = browser.new_page(viewport=viewport)
    page.set_default_timeout(8000)
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.route("**/*", lambda route: route.continue_() if route.request.url.startswith(base)
               else route.abort())
    assert page.goto(f"{base}/soc2").ok
    page.get_by_label("Name", exact=True).fill("Asa")
    page.get_by_role("button", name="Begin lifepath").click()
    def button(name):
        return page.get_by_role("button", name=name, exact=True)

    def heading(name):
        expect(page.locator("#phase-title")).to_have_text(name)

    def pick(kind, label, group=None):
        controls = page.locator("#controls")
        if group:
            controls = controls.get_by_role("group", name=group, exact=True)
        controls.get_by_role("radio", name=label, exact=True).check()
        button(kind).click()

    def train():
        while button("Improve skill").count():
            previous = page.locator("#explanation").inner_text()
            if button("Improve skill").is_disabled():
                page.locator('#controls input[name^="train-"]:not(:disabled)').first.check()
            button("Improve skill").click()
            expect(page.locator("#explanation")).not_to_have_text(previous)
        heading("Roll a career event")
        expect(page.locator("#last-roll")).to_be_empty()

    page.locator('[data-stat="STR"]').click()
    page.locator('[data-stat="SOC"]').click()
    expect(page.locator('[data-stat="STR"]')).to_contain_text("10 · DM +1")
    page.locator('[data-stat="STR"]').click()
    page.locator('[data-stat="SOC"]').click()
    expect(page.locator('[data-stat="STR"]')).to_contain_text("5 · DM −1")
    button("Confirm characteristics").click()
    expect(button("Confirm background")).to_be_disabled()
    pick("Confirm background", "Athletics", "Peasantry")
    expect(page.locator(".career-card[data-career]")).to_have_count(12)
    page.locator('[data-career="shaman"]').click()
    expect(button("Confirm career")).to_be_disabled()
    button("Return to characteristic assignment").click()
    heading("Assign characteristics")
    button("Reset assignment").click()
    button("Confirm characteristics").click()
    pick("Confirm background", "Athletics", "Peasantry")
    page.locator('[data-career="barbarian"]').click()
    expect(page.get_by_text("Retirement benefit tables")).to_be_visible()
    button("Confirm career").click()
    pick("Train Service skill", "Melee", "Service")

    service = page.locator("#controls").get_by_role("group", name="Service", exact=True)
    service.get_by_role("radio", name="Animals", exact=True).check()
    pick("Improve characteristic", "STR")
    expect(page.get_by_text("You have already used this term’s characteristic increase.")).to_be_visible()
    expect(service.get_by_role("radio", name="Animals", exact=True)).to_be_checked()
    train()
    button("Roll career event").click()
    heading("Career event")
    expect(page.locator("#last-roll")).to_contain_text("3 + 4 = 7")
    page.reload()
    heading("Career event")
    pick("Confirm choice", "Village")
    button("Roll Village event").click()
    expect(page.locator("#event-context")).to_contain_text("Marriage or close bond")
    expect(page.locator("#summary")).to_contain_text("Age 14")
    button("Acknowledge event").click()
    heading("Term complete")
    expect(page.locator("#summary")).to_contain_text("Age 18")
    expect(page.locator("#last-roll")).to_be_empty()

    button("Start another term").click()
    heading("Train for this term")
    train()
    button("Roll career event").click()
    expect(page.locator("#event-context")).to_contain_text("Spy")
    expect(page.locator("#last-roll")).to_contain_text("Success chance")
    expect(page.locator("#history")).not_to_contain_text("Your tribe sends you to spy")
    button("Roll INT check").click()
    pick("Confirm choice", "Scout")
    button("Acknowledge event").click()
    heading("Term complete")

    for term in [3, 4]:
        button("Start another term").click()
        heading("Train for this term")
        train()
        button("Roll career event").click()
        heading("Career event")
        expect(page.locator("#summary")).to_contain_text(f"Age {14 + 4 * (term - 1)}")
        button("Acknowledge event").click()
    heading("Aging")
    expect(page.locator("#event-context")).to_be_empty()
    expect(page.locator("#last-roll")).not_to_contain_text("Barbarian table")
    button("Roll aging").click()
    expect(page.locator("#last-roll")).to_contain_text("Aging has no effect this term.")
    button("Acknowledge aging").click()
    heading("Term complete")
    expect(page.locator("#last-roll")).to_be_empty()
    expect(page.locator("#history")).to_contain_text("Career term 4")

    button("Retire").click()
    button("Exchange a benefit for a skill").click()
    pick("Exchange benefit for a skill", "Archery")
    button("Acknowledge reward").click()
    for option, confirmation in [
        ("Purchase the equipment package", "Confirm: Buy equipment package"),
        ("Roll for gold", "Confirm: Roll gold"),
        ("Roll for a material benefit", "Confirm: Roll material benefit"),
    ]:
        button(option).click()
        button(confirmation).click()
        heading("Benefit reward")
        button("Acknowledge reward").click()
    expect(page.locator("#summary")).to_contain_text("Weapon budget: 60 GP")
    heading("Finalize your character")
    expect(page.locator("#controls").get_by_role("radio", name="Battlemage")).to_be_disabled()
    pick("Select trait", "Beast Friendship")
    pick("Select trait", "Armor Piercing")
    button("Finish character").click()
    heading("Character complete")
    expect(page.locator("#summary")).to_contain_text("25 GP")
    expect(page.locator("#summary")).to_contain_text("Beast Friendship")
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")

    def rename_to(name):
        page.get_by_text("Edit character name", exact=True).click()
        page.get_by_label("Character name", exact=True).fill(name)
        button("Rename character").click()
        expect(page.locator("#summary h3").first).to_have_text(name)

    def download_to(expected, filename):
        with page.expect_download() as download:
            button("Export JSON").click()
        assert download.value.suggested_filename == expected
        path = directory / filename
        download.value.save_as(path)
        return path

    rename_to("? / *")
    download_to("soc2-character.json", "fallback.json")
    rename_to("Éowyn / 測試")
    page.locator("#summary").get_by_text("Ally", exact=True).first.click()
    editor = page.locator("#summary details[open]")
    editor.get_by_label("Name", exact=True).fill("Mira")
    editor.get_by_label("Description", exact=True).fill("A village guide")
    editor.get_by_role("button", name="Save details", exact=True).click()
    expect(page.locator("#summary")).to_contain_text("Mira · Ally")
    page.locator("#summary").get_by_text("Additional language", exact=True).click()
    editor.get_by_label("Name", exact=True).fill("Old Tongue")
    editor.get_by_role("button", name="Save details", exact=True).click()
    expect(page.locator("#summary")).to_contain_text("Old Tongue · Additional language")
    path = download_to("Éowyn-測試-soc2-character.json", "asa.json")
    exported = json.loads(path.read_text())
    assert exported["data_version"] == "human-2"
    assert exported["state"]["phase"] == "done"
    assert exported["state"]["terms"][-1]["end_age"] == 30
    assert exported["state"]["name"] == "Éowyn / 測試"

    page.get_by_role("button", name="New character", exact=True).click()
    expect(page.get_by_role("heading", name="Create a character")).to_be_visible()
    page.get_by_label("Resume", exact=True).select_option(exported["id"])
    expect(page.get_by_role("heading", name="Character complete")).to_be_visible()
    page.get_by_label("Import JSON").set_input_files(path)
    expect(page.locator("#saved-character option")).to_have_count(3)
    assert page.locator("#saved-character").input_value() != exported["id"]
    expect(page.get_by_role("heading", name="Character complete")).to_be_visible()
    expect(page.locator("#summary")).to_contain_text("Old Tongue · Additional language")
    button("New character").click()
    page.get_by_label("Name", exact=True).fill("Iria")
    button("Begin lifepath").click()
    button("Confirm characteristics").click()
    pick("Confirm background", "Athletics", "Peasantry")
    page.locator('[data-career="sorcerer"]').click()
    button("Confirm career").click()
    pick("Train Service skill", "Sorcery", "Service")
    heading("Train for this term")
    train()
    button("Roll career event").click()
    expect(page.locator("#event-context")).to_contain_text("Fame")
    button("Acknowledge event").click()
    button("Retire").click()
    button("Roll for a material benefit").click()
    button("Confirm: Roll material benefit").click()
    button("Acknowledge reward").click()
    button("Roll for gold").click()
    button("Confirm: Roll gold").click()
    button("Acknowledge reward").click()
    pick("Select trait", "Battlemage")
    pick("Learn selected spell", "Animate Dead")
    pick("Learn selected spell", "Battle Zeal")
    pick("Learn selected spell", "Scrying")
    button("Finish character").click()
    heading("Character complete")
    expect(page.locator("#controls")).to_contain_text("Known spells")
    assert not errors, errors
    page.close()


def main():
    with tempfile.TemporaryDirectory() as temp, socket.socket() as listener, sync_playwright() as playwright:
        directory = Path(temp)
        listener.bind(("127.0.0.1", 0))
        port = listener.getsockname()[1]
        faces = []

        def die(sides):
            face = faces.pop(0)
            assert 1 <= face <= sides
            return face

        app.dependency_overrides[save_root] = lambda: directory / "saves"
        app.dependency_overrides[get_die] = lambda: die
        server = uvicorn.Server(uvicorn.Config(app, log_level="error"))
        thread = threading.Thread(target=server.run, kwargs={"sockets": [listener]}, daemon=True)
        thread.start()
        try:
            for _ in range(100):
                if server.started:
                    break
                time.sleep(0.05)
            assert server.started
            browser = playwright.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH"))
            for width, height in ((1280, 900), (390, 844)):
                faces[:] = [3, 4, 3, 4, 2, 2, 4, 4, 4, 4, 3, 3, 3, 3, 2, 1, 6, 6, 2, 1]
                exercise(browser, f"http://127.0.0.1:{port}", {"width": width, "height": height}, directory)
                assert not faces
                print(f"{width}×{height}: creation, resume, final sheet and JSON round-trip passed")
            browser.close()
        finally:
            server.should_exit = True
            thread.join(timeout=5)
            app.dependency_overrides.clear()


if __name__ == "__main__":
    main()
