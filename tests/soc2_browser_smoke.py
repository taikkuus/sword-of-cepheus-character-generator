"""Run with Playwright installed and CHROMIUM_PATH pointing to a local browser."""
import json
import os
import socket
import tempfile
import threading
import time
from pathlib import Path

import httpx
import uvicorn
from playwright.sync_api import expect, sync_playwright

from app.main import app
from app.soc2 import get_die, save_root
from tests.test_soc2_final_verification import JournalGame


def exercise(browser, base, viewport, directory, edge_saves):
    context = browser.new_context(viewport=viewport)
    page = context.new_page()
    page.set_default_timeout(8000)
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    context.route("**/*", lambda route: route.continue_() if route.request.url.startswith(base)
               else route.abort())
    assert page.goto(f"{base}/soc2").ok
    if viewport["width"] > 840:
        assert page.locator(".fantasy-panel").evaluate_all("""panels => new Set(panels.map(p => p.clientHeight)).size === 1
            && panels.every(p => getComputedStyle(p).overflowY === "auto")
            && document.body.scrollHeight === window.innerHeight""")
    else:
        assert page.locator(".fantasy-panel").evaluate_all(
            'panels => panels.every(p => getComputedStyle(p).overflowY === "visible")')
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
    if viewport["width"] > 840:
        stage = page.locator(".stage")
        stage.evaluate("el => el.scrollTop = el.scrollHeight")
        assert stage.evaluate("el => el.scrollTop > 0")
    page.locator('[data-career="shaman"]').click()
    expect(button("Confirm career")).to_be_disabled()
    button("Return to characteristic assignment").click()
    heading("Assign characteristics")
    if viewport["width"] > 840:
        assert stage.evaluate("el => el.scrollTop === 0")
    button("Reset assignment").click()
    button("Confirm characteristics").click()
    pick("Confirm background", "Athletics", "Peasantry")
    page.locator('[data-career="barbarian"]').click()
    expect(page.get_by_text("Retirement benefit tables")).to_be_visible()
    expect(page.locator(".career-preview th").filter(has_text="Row")).to_have_count(0)
    expect(page.locator(".career-preview th").filter(has_text="Roll")).to_have_count(0)
    expect(page.locator('#history li').filter(has_text="Background: Peasantry")).to_have_count(1)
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
    page.locator('[data-benefit-mode="exchange"]').click()
    pick("Exchange benefit for a skill", "Archery")
    button("Acknowledge reward").click()
    for option, confirmation in [
        ("Purchase the equipment package", "Confirm: Buy equipment package"),
        ("Roll for gold", "Confirm: Roll gold"),
        ("Roll for a material benefit", "Confirm: Roll material benefit"),
    ]:
        mode = {"Purchase the equipment package": "package", "Roll for gold": "gold",
                "Roll for a material benefit": "material"}[option]
        page.locator(f'[data-benefit-mode="{mode}"]').click()
        button(confirmation).click()
        heading("Benefit reward")
        button("Acknowledge reward").click()
    expect(page.locator("#summary")).to_contain_text("Weapon budget: 60 GP")
    heading("Finalize your character")
    page.get_by_label("Filter traits").select_option("Unavailable")
    page.get_by_label("Search traits").fill("battlemage")
    expect(page.locator("#controls").get_by_role("radio", name="Battlemage")).to_be_disabled()
    expect(page.locator(".trait-grid")).to_contain_text("Sorcery 1+ (current 0)")
    page.get_by_label("Search traits").fill("")
    page.get_by_label("Filter traits").select_option("Eligible")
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
    assert exported["data_version"] == "human-4"
    assert sum(line["text"].startswith("Background: Peasantry") for line in exported["state"]["log"]) == 2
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
    page.get_by_label("Name", exact=True).fill("Adela")
    button("Begin lifepath").click()
    button("Confirm characteristics").click()
    pick("Confirm background", "Athletics", "Peasantry")
    page.locator('[data-career="noble"]').click()
    expect(page.locator(".selected-career")).to_contain_text("SOC 10+ (current 10)")
    button("Confirm career").click()
    pick("Train Service skill", "Govern", "Service")
    heading("Train for this term")
    page.locator("#controls").get_by_role("group", name="Service", exact=True).get_by_role(
        "radio", name="Govern", exact=True).check()
    expect(page.locator("#controls").get_by_role("group", name="Specialist", exact=True).get_by_role(
        "radio", name="Govern", exact=True)).to_be_checked()
    button("Improve skill").click()
    expect(page.locator("#summary")).to_contain_text("Govern 2")
    pick("Improve skill", "Melee", "Service")
    heading("Roll a career event")
    button("Roll career event").click()
    expect(page.locator("#event-context")).to_contain_text("Hunting")
    expect(page.locator("#event-context ul ul ul")).to_have_count(3)
    pick("Confirm choice", "Animals")
    button("Acknowledge event").click()
    expect(page.locator("#history")).to_contain_text("Gained Animals 1")
    expect(page.locator("#history")).not_to_contain_text("Chose Animals")
    if viewport["width"] > 840:
        history = page.locator(".log-panel")
        history.evaluate("el => { el.style.fontSize = '24px'; el.scrollTop = 0; }")
        assert history.evaluate("el => el.scrollHeight > el.clientHeight")
    button("Start another term").click()
    heading("Train for this term")
    if viewport["width"] > 840:
        assert history.evaluate("el => el.scrollTop === 0")
        history.evaluate("el => el.scrollTop = el.scrollHeight")
    train()
    button("Roll career event").click()
    expect(page.locator("#event-context")).to_contain_text("Elevated")
    button("Acknowledge event").click()
    if viewport["width"] > 840:
        assert history.evaluate("el => el.scrollHeight - el.scrollTop - el.clientHeight < 3")
    button("Retire").click()
    page.locator('[data-benefit-mode="package"]').click()
    expect(page.locator("#benefit-details")).to_contain_text("81 GP")
    expect(page.locator("#benefit-details table")).to_have_count(0)
    button("Confirm: Buy equipment package").click()
    button("Acknowledge reward").click()
    expect(page.locator('[data-benefit-mode="package"]')).to_be_disabled()
    page.locator('[data-benefit-mode="exchange"]').click()
    expect(button("Exchange benefit for a skill")).to_be_disabled()
    button("Cancel benefit choice").click()
    page.locator('[data-benefit-mode="material"]').click()
    expect(page.locator("#benefit-details table")).to_contain_text("Steed")
    expect(page.locator("#benefit-details th").filter(has_text="Gold")).to_have_count(0)
    button("Confirm: Roll material benefit").click()
    expect(page.locator("#last-roll")).to_contain_text("150 GP Steed allowance")
    button("Acknowledge reward").click()
    expect(page.locator('[data-benefit-mode="exchange"]')).to_be_disabled()
    page.locator('[data-benefit-mode="gold"]').click()
    expect(page.locator("#benefit-details th").filter(has_text="Material")).to_have_count(0)
    button("Confirm: Roll gold").click()
    button("Acknowledge reward").click()
    page.get_by_label("Filter traits").select_option("Eligible")
    page.get_by_label("Search traits").fill("profession")
    page.get_by_role("radio", name="Profession", exact=True).focus()
    page.keyboard.press("Space")
    expect(button("Select trait")).to_be_disabled()
    page.get_by_label("Name your profession").fill("Bailiff")
    button("Select trait").click()
    button("Finish character").click()
    heading("Character complete")
    expect(page.locator("#controls")).to_contain_text("Profession · Bailiff")
    expect(page.locator("#controls")).to_contain_text("Material allowances")
    expect(page.locator("#history")).to_contain_text("Purchased Noble equipment package, including 81 GP")
    # A package can use the final benefit. A later entitlement must still
    # appear when the acknowledgment step produced no separate log entry.
    assert page.evaluate("""lines => logHighlights(lines.map((text, index) => ({
        id: -index - 1, term: 2, dice: [], text,
    }))).map(row => row.text)""", [
        "Spent on package: -1 benefit(s).", "Gained Saber.", "Equipment package includes 81 GP.",
        "Gained Referee review: remaining trait selection (deferred by player).",
    ]) == [
        "Purchased Noble equipment package, including 81 GP.",
        "Gained Referee review: remaining trait selection (deferred by player).",
    ]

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
    page.locator('[data-benefit-mode="material"]').click()
    button("Confirm: Roll material benefit").click()
    button("Acknowledge reward").click()
    page.locator('[data-benefit-mode="gold"]').click()
    button("Confirm: Roll gold").click()
    button("Acknowledge reward").click()
    pick("Select trait", "Battlemage")
    expect(button("Learn selected spells")).to_be_disabled()
    page.get_by_label("Search spells").fill("banish")
    page.get_by_role("checkbox", name="Select Banishment", exact=True).check()
    page.get_by_label("Search spells").fill("")
    page.get_by_label("Filter spells").select_option("Arcane")
    expect(page.get_by_role("checkbox", name="Select Banishment", exact=True)).to_have_count(0)
    page.get_by_label("Search spells").fill("Battle Zeal")
    page.get_by_role("checkbox", name="Select Battle Zeal", exact=True).check()
    button("Save spell draft").click()
    expect(page.locator("#notice")).to_have_text("Progress saved.")
    draft = download_to("Iria-soc2-character.json", "iria-draft.json")
    data = json.loads(draft.read_text())
    assert data["state"]["spell_draft"] == ["Banishment", "Battle Zeal"]
    assert not data["state"]["known_spells"]
    page.reload()
    expect(page.get_by_role("checkbox", name="Select Banishment", exact=True)).to_be_checked()
    page.get_by_label("Import JSON").set_input_files(draft)
    expect(page.locator("#notice")).to_have_text("Progress saved.")
    expect(page.get_by_role("checkbox", name="Select Battle Zeal", exact=True)).to_be_checked()
    page.get_by_label("Search spells").fill("Scrying")
    page.get_by_role("checkbox", name="Select Scrying", exact=True).check()
    page.get_by_label("Search spells").fill("healing")
    expect(page.locator(".spell-results input").first).to_be_disabled()
    button("Learn selected spells").click()
    saved = download_to("Iria-soc2-character.json", "iria-learned.json")
    assert json.loads(saved.read_text())["state"]["known_spells"] == ["Banishment", "Battle Zeal", "Scrying"]
    button("Finish character").click()
    heading("Character complete")
    expect(page.locator("#controls")).to_contain_text("Known spells")
    page.locator("#controls").get_by_text("Battle Zeal", exact=True).click()
    expect(page.locator("#controls details[open]")).to_contain_text("Core rulebook")
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
    page.get_by_label("Import JSON").set_input_files(edge_saves["potion"])
    heading("Career event")
    expect(page.locator("#last-roll")).to_contain_text("D66 (3, 5) = 35")
    expect(page.locator("#last-roll")).to_contain_text("Gained Potion of Love")
    expect(page.locator("#history")).not_to_contain_text("Potion tens")
    page.locator("#last-roll").get_by_text("Potion of Love", exact=True).click()
    expect(page.locator("#last-roll")).to_contain_text("1d6+6 turns")
    button("Acknowledge event").click()
    expect(page.locator("#last-roll")).to_be_empty()

    page.get_by_label("Import JSON").set_input_files(edge_saves["dead"])
    heading("The lifepath has ended")
    expect(page.locator("#controls")).to_contain_text("Deceased · Age at death 34")
    expect(page.locator("#controls")).to_contain_text("6 unclaimed benefits")
    expect(page.locator("#saved-character").locator("option:checked")).to_contain_text("(deceased)")
    expect(button("Export lifepath history")).to_be_enabled()
    expect(button("Finish character")).to_have_count(0)
    manage_saved_characters(page, base)
    assert not errors, errors
    context.close()



def manage_saved_characters(page, base):
    manager = page.locator("#character-manager")
    confirmation = page.locator("#confirm-deletion")
    status = page.locator("#character-manager-status")
    search = page.get_by_label("Search characters", exact=True)
    sort = page.get_by_label("Sort by name", exact=True)
    browser_library = "soc2-v1-library"
    active_key = "soc2-v1-active"

    def button(name, scope=page):
        return scope.get_by_role("button", name=name, exact=True)

    def row(name):
        return manager.locator("li").filter(has=page.get_by_text(name, exact=True))

    def create(name):
        button("New character").click()
        page.get_by_label("Name", exact=True).fill(name)
        button("Begin lifepath").click()
        expect(page.locator("#summary h3").first).to_have_text(name)
        return page.evaluate("(key) => localStorage.getItem(key)", active_key)

    def open_manager():
        button("Manage characters").click()
        expect(manager).to_be_visible()
        expect(manager.get_by_text("Noble · Age 22 · Completed", exact=True)).to_be_visible()
        assert manager.evaluate("el => el.getBoundingClientRect().width <= window.innerWidth")

    def close_manager():
        button("Close", manager).click()
        expect(manager).to_be_hidden()

    def snapshot():
        return page.evaluate("(key) => JSON.parse(localStorage.getItem(key))", browser_library)

    dead_id = page.evaluate("(key) => localStorage.getItem(key)", active_key)
    open_manager()
    expect(manager.get_by_text("Barbarian · Age 34 · Deceased", exact=True)).to_be_visible()
    expect(manager.get_by_text("Sorcerer · Age 18 · In progress", exact=True).first).to_be_visible()
    assert manager.locator("li small").count() >= 2
    names = manager.locator("li strong").all_text_contents()
    sort.select_option("desc")
    assert manager.locator("li strong").all_text_contents() == names[::-1]
    sort.select_option("asc")
    search.fill("ADELA")
    expect(manager.locator("li strong")).to_have_text(["Adela"])
    row("Adela").get_by_text("Rename", exact=True).click()
    row("Adela").get_by_label("Character name", exact=True).fill("Noble Rowan")
    button("Rename character", row("Adela")).click()
    expect(status).to_have_text("Renamed to Noble Rowan.")
    expect(manager.get_by_text("No characters match your search.")).to_be_visible()
    search.fill("rowan")
    expect(manager.locator("li strong")).to_have_text(["Noble Rowan"])
    assert page.evaluate("(key) => localStorage.getItem(key)", active_key) == dead_id
    with page.expect_download() as download:
        button("Export JSON", row("Noble Rowan")).click()
    assert download.value.suggested_filename == "Noble-Rowan-soc2-character.json"
    backup = json.loads(download.value.path().read_text())
    assert backup["state"]["name"] == "Noble Rowan"
    button("Resume", row("Noble Rowan")).click()
    expect(manager).to_be_hidden()
    expect(page.locator("#summary h3").first).to_have_text("Noble Rowan")

    local_ids = [create(name) for name in ("Alba Local", "Mira Local", "Zed Local")]
    doomed_ids = [create(name) for name in ("Bea Delete", "Rune Delete", "Tara Delete")]
    open_manager()
    search.fill("alba")
    manager.get_by_role("checkbox", name="Select Alba Local").check()
    search.fill("mira")
    manager.get_by_role("checkbox", name="Select Mira Local").check()
    expect(page.locator("#character-selection")).to_have_text("2 selected")
    button("Remove selected from browser", manager).click()
    expect(status).to_have_text("Removed 2 characters from this browser. Server saves were kept.")
    assert not set(local_ids[:2]) & snapshot().keys()
    assert all(page.request.get(f"{base}/api/soc2/characters/{key}").ok for key in local_ids[:2])

    search.fill("zed")
    button("Resume", row("Zed Local")).click()
    expect(page.locator("#summary h3").first).to_have_text("Zed Local")
    other_tab = page.context.new_page()
    try:
        other_tab.goto(f"{base}/soc2")
        expect(other_tab.locator("#summary h3").first).to_have_text("Zed Local")
        open_manager()
        button("Remove from browser", row("Zed Local")).click()
        expect(status).to_contain_text("Server saves were kept.")
        expect(other_tab.locator("#phase-title")).to_have_text("Create a character")
        assert page.request.get(f"{base}/api/soc2/characters/{local_ids[-1]}").ok
    finally:
        other_tab.close()
    assert page.evaluate("(key) => localStorage.getItem(key)", active_key) is None
    close_manager()
    page.reload()
    expect(page.locator("#phase-title")).to_have_text("Create a character")

    open_manager()
    search.fill("deceased")
    dead = manager.locator("li").filter(has_text="Barbarian · Age 34 · Deceased")
    button("Resume", dead).click()
    expect(page.locator("#phase-title")).to_have_text("The lifepath has ended")
    open_manager()
    search.fill("deceased")
    button("Delete permanently", dead).click()
    expect(confirmation).to_be_visible()
    expect(button("Cancel", confirmation)).to_be_focused()
    page.keyboard.press("Escape")
    expect(confirmation).to_be_hidden()
    assert page.request.get(f"{base}/api/soc2/characters/{dead_id}").ok
    page.evaluate("(id) => localStorage.setItem('soc2-spell-draft-' + id, '[]')", dead_id)
    button("Delete permanently", dead).click()
    button("Delete permanently", confirmation).click()
    expect(status).to_have_text("Permanently deleted 1 character.")
    assert page.request.get(f"{base}/api/soc2/characters/{dead_id}").status == 404
    assert dead_id not in snapshot()
    assert page.evaluate("(id) => localStorage.getItem('soc2-spell-draft-' + id)", dead_id) is None
    assert page.evaluate("(key) => localStorage.getItem(key)", active_key) is None
    expect(page.locator("#phase-title")).to_have_text("Create a character")

    search.fill(" delete")
    for name in ("Bea Delete", "Rune Delete", "Tara Delete"):
        manager.get_by_role("checkbox", name=f"Select {name}", exact=True).check()
    button("Permanently delete selected", manager).click()
    expect(confirmation.locator("li")).to_have_count(3)
    # A save updated elsewhere after confirmation opened must survive this attempt.
    edited = page.request.post(f"{base}/api/soc2/characters/{doomed_ids[-1]}/actions", data={
        "revision": 0, "action_id": "831d26c0-1f69-4a12-a8b9-de012715c687",
        "action": {"kind": "rename", "value": "Tara Delete Later"},
    })
    assert edited.ok
    button("Delete permanently", confirmation).click()
    expect(status).to_contain_text("Permanently deleted 2 characters.")
    expect(status).to_contain_text("Review the latest save before deleting it.")
    assert all(page.request.get(f"{base}/api/soc2/characters/{key}").status == 404 for key in doomed_ids[:2])
    assert page.request.get(f"{base}/api/soc2/characters/{doomed_ids[-1]}").ok
    expect(manager.get_by_role("checkbox", name="Select Tara Delete Later")).to_be_checked()
    button("Delete permanently", row("Tara Delete Later")).click()
    button("Delete permanently", confirmation).click()
    expect(status).to_have_text("Permanently deleted 1 character.")
    expect(button("Permanently delete selected", manager)).to_be_disabled()
    assert page.request.get(f"{base}/api/soc2/characters/{doomed_ids[-1]}").status == 404
    assert page.request.get(f'{base}/api/soc2/characters/{backup["id"]}').ok
    close_manager()
    page.reload()
    expect(page.locator("#phase-title")).to_have_text("Create a character")
    assert not {dead_id, *local_ids, *doomed_ids} & snapshot().keys()


def edge_characters(base, faces, directory):
    """Journal API fixtures let the browser exercise resolved reward and death states."""
    def export(game, filename):
        path = directory / filename
        path.write_text(json.dumps(game.client.get(game.url + "/export").json()), encoding="utf-8")
        return path

    with httpx.Client(base_url=base) as client:
        potion = JournalGame(client, faces)
        potion.setup("Sorcerer", "Sorcery")
        potion.train("Healing", "Natural Philosophy")
        potion.act("event", faces=(4, 6))
        potion.act("roll_step", faces=(3, 5))
        dead = JournalGame(client, faces, rolled=True)
        dead.act("roll_stats", faces=(1, 1, 1, 1, 1, 1, 4, 4, 4, 5, 4, 6))
        dead.setup("Barbarian", "Melee", scores=(2, 2, 2, 8, 9, 10))
        dead.train("Survival", "Athletics")
        for term in range(1, 6):
            if term > 1:
                dead.act("continue")
                dead.train(*(("Survival", "Melee") if term < 4 else ("Survival",)))
            dead.act("event", faces=(4, 4))
            dead.act("acknowledge")
            if term >= 4:
                dead.act("roll_step", faces=(1, 1))
            if term == 4:
                dead.act("acknowledge")
        dead.act("resolve", value=next(label for label in dead.view["actions"]["resolve"] if "END −2" in label))
        dead.act("roll_step", faces=(1, 1))
        dead.act("acknowledge")
        return {"potion": export(potion, "potion.json"), "dead": export(dead, "dead.json")}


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
            base = f"http://127.0.0.1:{port}"
            edge_saves = edge_characters(base, faces, directory)
            for width, height in ((1280, 900), (390, 844)):
                faces[:] = [3, 4, 3, 4, 2, 2, 4, 4, 4, 4, 3, 3, 3, 3, 2, 1, 3, 3, 6, 6, 3, 2, 6, 6, 2, 1]
                exercise(browser, base, {"width": width, "height": height}, directory, edge_saves)
                assert not faces
                print(f"{width}×{height}: Barbarian, Noble and Sorcerer flows, layout, JSON round-trips and saved-character management passed")
            browser.close()
        finally:
            server.should_exit = True
            thread.join(timeout=5)
            app.dependency_overrides.clear()


if __name__ == "__main__":
    main()
