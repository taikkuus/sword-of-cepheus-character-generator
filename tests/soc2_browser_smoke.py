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

from tests.fantasy_dev import app
from app.soc2 import get_die, get_rules_version, save_root
from app.soc2_browser import get_command_die
from tests.test_soc2_final_verification import JournalGame


def start_lifepath(page):
    page.get_by_role("button", name="Continue to species selection", exact=True).click()
    page.get_by_role("button", name="Confirm species and begin lifepath", exact=True).click()


def browser_document(page, key=None):
    if key is None:
        key = page.locator("#saved-character").input_value()
    return page.evaluate("(id) => readBrowserSave(id)", key)


def exercise(browser, base, viewport, directory, edge_saves, screenshots):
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
    start_lifepath(page)
    def button(name):
        return page.get_by_role("button", name=name, exact=True)

    def heading(name):
        expect(page.locator("#phase-title")).to_have_text(name)

    def pick(kind, label, group=None):
        controls = page.locator("#controls")
        if group:
            controls = controls.get_by_role("group", name=group, exact=True)
        controls.get_by_role("checkbox" if kind == "Confirm Selected Traits" else "radio",
                             name=label, exact=True).check()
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
        page.set_viewport_size({"width": 1700, "height": viewport["height"]})
        assert page.locator(".career-grid").evaluate("el => getComputedStyle(el).gridTemplateColumns.split(' ').length") == 6
        page.set_viewport_size(viewport)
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

    page.get_by_role("button", name="Continue as Barbarian").click()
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
        page.get_by_role("button", name="Continue as Barbarian").click()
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
    page.locator('[data-benefit-mode="exchange"]').click()
    archery = page.locator(".choice-exchange article").filter(has=page.get_by_role("radio", name="Archery", exact=True))
    expect(archery).to_contain_text("Already exchanged")
    expect(archery.get_by_role("radio")).to_be_disabled()
    width = button("Exchange benefit for a skill").bounding_box()["width"]
    assert width == button("Cancel benefit choice").bounding_box()["width"]
    button("Cancel benefit choice").click()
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
    expect(page.locator("#controls").get_by_role("checkbox", name="Battlemage")).to_be_disabled()
    expect(page.locator(".trait-grid")).to_contain_text("Sorcery 1+ (current 0)")
    page.locator(".trait-grid .mechanic-summary").click()
    expect(page.locator("#controls").get_by_role("checkbox", name="Battlemage")).not_to_be_checked()
    page.get_by_label("Search traits").fill("")
    page.get_by_label("Filter traits").select_option("Eligible")
    expect(page.locator(".trait-grid")).to_contain_text("No prerequisites.")
    selected_trait = page.get_by_role("checkbox", name="Beast Friendship", exact=True)
    selected_card = selected_trait.locator("xpath=ancestor::article")
    selected_card.locator(".mechanic-summary").click()
    expect(selected_trait).to_be_checked()
    inspected_card = page.get_by_role("button", name="Details for Thrower").locator("xpath=ancestor::article")
    assert selected_card.evaluate("el => getComputedStyle(el).backgroundColor") != inspected_card.evaluate(
        "el => getComputedStyle(el).backgroundColor")
    inspect_details(page, "Details for Thrower", "Thrower", layout=".trait-grid")
    expect(selected_trait).to_be_checked()
    expect(inspected_card.get_by_role("checkbox")).not_to_be_checked()
    page.get_by_label("Search traits").fill("armor piercing")
    page.get_by_role("checkbox", name="Armor Piercing", exact=True).check()
    page.get_by_label("Filter traits").select_option("All Traits")
    expect(page.locator(".trait-toolbar")).to_contain_text("2 pending")
    page.reload()
    heading("Finalize your character")
    expect(page.locator(".trait-toolbar")).to_contain_text("2 pending")
    with page.expect_download() as draft_export:
        page.locator("#export-character").click()
    trait_save = json.loads(Path(draft_export.value.path()).read_text())
    assert [pick["name"] for pick in trait_save["state"]["trait_draft"]] == ["Beast Friendship", "Armor Piercing"]
    response = page.request.post(f"{base}/api/soc2/import", data=trait_save)
    assert response.ok and response.json()["state"]["trait_draft"] == trait_save["state"]["trait_draft"]
    if screenshots and viewport["width"] > 840:
        page.locator(".trait-toolbar summary").click()
        page.screenshot(path=screenshots / "batch-traits.png", animations="disabled")
    button("Confirm Selected Traits").click()
    button("Finish character").click()
    heading("Character complete")
    expect(page.locator("#summary")).to_contain_text("25 GP")
    expect(page.locator("#summary")).to_contain_text("Beast Friendship")
    if viewport["width"] > 840:
        page.set_viewport_size({"width": 1580, "height": viewport["height"]})
        assert page.locator(".completed-sheet").evaluate(
            "el => getComputedStyle(el).gridTemplateColumns.split(' ').length") == 5
        page.set_viewport_size(viewport)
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
    download_to("fantasy-lifepath-character.json", "fallback.json")
    rename_to("Éowyn / 測試")
    page.locator("#summary").get_by_text("Ally", exact=True).first.click()
    editor = page.locator("#summary details[open]")
    editor.get_by_label("Name", exact=True).fill("Mira")
    editor.get_by_label("Description", exact=True).fill("A village guide")
    editor.get_by_role("button", name="Save details", exact=True).click()
    expect(page.locator("#summary")).to_contain_text("Mira · Ally")
    page.locator("#summary").get_by_text("EDU-based additional language", exact=True).click()
    editor.get_by_label("Name", exact=True).fill("Old Tongue")
    editor.get_by_role("button", name="Save details", exact=True).click()
    expect(page.locator("#summary")).to_contain_text("Old Tongue · EDU-based additional language")
    path = download_to("Éowyn-測試-fantasy-lifepath-character.json", "asa.json")
    exported = json.loads(path.read_text())
    assert exported["data_version"] == "species-1" and exported["state"]["species"] == "human"
    assert sum(line["text"].startswith("Background: Peasantry") for line in exported["state"]["log"]) == 2
    assert exported["state"]["phase"] == "done"
    assert exported["state"]["terms"][-1]["end_age"] == 30
    assert exported["state"]["name"] == "Éowyn / 測試"

    page.get_by_role("button", name="New character", exact=True).click()
    expect(page.get_by_role("heading", name="Character setup")).to_be_visible()
    page.get_by_label("Resume", exact=True).select_option(exported["id"])
    expect(page.get_by_role("heading", name="Character complete")).to_be_visible()
    page.get_by_label("Import JSON").set_input_files(path)
    expect(page.locator("#saved-character option")).to_have_count(3)
    assert page.locator("#saved-character").input_value() != exported["id"]
    expect(page.get_by_role("heading", name="Character complete")).to_be_visible()
    expect(page.locator("#summary")).to_contain_text("Old Tongue · EDU-based additional language")

    button("New character").click()
    page.get_by_label("Name", exact=True).fill("Adela")
    start_lifepath(page)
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
    expect(page.locator("#event-context")).not_to_contain_text("Possible consequences")
    expect(page.locator("#controls").get_by_role("radio", name="Animals", exact=True)).to_be_visible()
    pick("Confirm choice", "Animals")
    button("Acknowledge event").click()
    expect(page.locator("#history")).to_contain_text("Gained Animals 1")
    expect(page.locator("#history")).not_to_contain_text("Chose Animals")
    if viewport["width"] > 840:
        history = page.locator(".log-panel")
        history.evaluate("el => { el.style.fontSize = '24px'; el.scrollTop = 0; }")
        assert history.evaluate("el => el.scrollHeight > el.clientHeight")
    page.get_by_role("button", name="Continue as Noble").click()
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
    page.get_by_role("checkbox", name="Profession", exact=True).focus()
    page.keyboard.press("Space")
    expect(button("Confirm Selected Traits")).to_be_disabled()
    page.get_by_label("Name your profession").fill("Bailiff")
    button("Confirm Selected Traits").click()
    button("Finish character").click()
    heading("Character complete")
    expect(page.locator("#controls")).to_contain_text("Profession · Bailiff")
    inspect_details(page, "Profession · Bailiff", "Profession · Bailiff", layout=".completed-sheet")
    allowance = page.locator("#controls").get_by_role("button", name="Steed budget: 150 GP", exact=True)
    allowance.click()
    popover = page.locator("#mechanical-detail")
    popover.get_by_label("Name", exact=True).fill("Stardust")
    page.keyboard.press("Escape")
    allowance.click()
    expect(popover.get_by_label("Name", exact=True)).to_have_value("Stardust")
    popover.get_by_label("Description", exact=True).fill("Named at the table")
    popover.get_by_role("button", name="Save details", exact=True).click()
    expect(page.locator("#controls")).to_contain_text("Stardust · Steed budget: 150 GP")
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
    start_lifepath(page)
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
    pick("Confirm Selected Traits", "Battlemage")
    expect(button("Learn selected spells")).to_be_disabled()
    page.get_by_label("Search spells").fill("banish")
    banishment = page.get_by_role("checkbox", name="Select Banishment", exact=True)
    banishment_card = banishment.locator("xpath=ancestor::article")
    banishment_card.click(position={"x": 4, "y": 4})
    expect(banishment).to_be_checked()
    banishment_card.locator(".mechanic-summary").click()
    expect(banishment).not_to_be_checked()
    banishment_card.click(position={"x": 4, "y": 4})
    expect(banishment).to_be_checked()
    page.get_by_label("Search spells").fill("")
    page.get_by_label("Filter spells").select_option("Arcane")
    expect(page.get_by_role("checkbox", name="Select Banishment", exact=True)).to_have_count(0)
    page.get_by_label("Search spells").fill("Battle Zeal")
    battle_zeal = page.get_by_role("checkbox", name="Select Battle Zeal", exact=True)
    page.get_by_role("button", name="Details for Battle Zeal", exact=True).click()
    expect(page.locator("#mechanical-detail")).to_be_visible()
    expect(battle_zeal).not_to_be_checked()
    page.keyboard.press("Escape")
    battle_zeal.locator("xpath=ancestor::article").get_by_text("Battle Zeal", exact=True).click()
    expect(battle_zeal).to_be_checked()
    expect(button("Save spell draft")).to_have_count(0)
    expect(page.locator(".spell-toolbar")).to_contain_text("2 pending")
    page.get_by_text("Review pending spells", exact=True).click()
    expect(button("Remove Banishment")).to_be_visible()
    inspect_details(page, "Details for Battle Zeal", "Battle Zeal", layout=".spell-results")
    expect(page.get_by_role("checkbox", name="Select Battle Zeal", exact=True)).to_be_checked()
    irias_id = page.locator("#saved-character").input_value()
    page.get_by_label("Resume", exact=True).select_option(exported["id"])
    heading("Character complete")
    page.get_by_label("Resume", exact=True).select_option(irias_id)
    expect(page.locator(".spell-toolbar")).to_contain_text("2 pending")
    page.reload()
    expect(page.get_by_role("checkbox", name="Select Banishment", exact=True)).to_be_checked()
    draft_action_path = "**/api/soc2/local/actions"
    def fail_draft_export(route):
        assert route.request.post_data_json["command"]["action"]["kind"] == "spell_draft"
        route.abort()
    page.route(draft_action_path, fail_draft_export, times=1)
    button("Export JSON").click()
    expect(page.locator("#notice")).to_contain_text("The draft could not be included")
    expect(page.locator(".spell-toolbar")).to_contain_text("2 pending")
    draft = download_to("Iria-fantasy-lifepath-character.json", "iria-draft.json")
    data = json.loads(draft.read_text())
    assert data["state"]["spell_draft"] == ["Banishment", "Battle Zeal"]
    assert not data["state"]["known_spells"]
    page.reload()
    expect(page.get_by_role("checkbox", name="Select Banishment", exact=True)).to_be_checked()
    page.get_by_label("Import JSON").set_input_files(draft)
    expect(page.locator("#notice")).to_have_text("Progress saved in this browser.")
    expect(page.get_by_role("checkbox", name="Select Battle Zeal", exact=True)).to_be_checked()
    page.get_by_label("Search spells").fill("Scrying")
    page.get_by_role("checkbox", name="Select Scrying", exact=True).check()
    page.get_by_label("Search spells").fill("healing")
    expect(page.locator(".spell-results input").first).to_be_disabled()
    page.locator(".spell-results .mechanic-summary").first.click()
    expect(page.locator(".spell-results input").first).not_to_be_checked()
    expect(page.locator(".spell-toolbar")).to_contain_text("3 pending")
    button("Learn selected spells").click()
    saved = download_to("Iria-fantasy-lifepath-character.json", "iria-learned.json")
    assert json.loads(saved.read_text())["state"]["known_spells"] == ["Banishment", "Battle Zeal", "Scrying"]
    button("Finish character").click()
    heading("Character complete")
    expect(page.locator("#controls")).to_contain_text("Known spells")
    page.locator("#controls").get_by_role("button", name="Battle Zeal", exact=True).click()
    expect(page.locator("#mechanical-detail")).to_contain_text("Core rulebook · p.")
    expect(page.locator("#mechanical-detail")).to_contain_text("Casting time")
    metadata = page.locator("#mechanical-detail .spell-metadata")
    assert metadata.locator("dt").first.evaluate("el => getComputedStyle(el).color") != (
        metadata.locator("dd").first.evaluate("el => getComputedStyle(el).color")
    )
    expect(page.locator("#mechanical-detail .detail-critical")).to_have_text("Critical success")
    second = page.locator("#controls").get_by_role("button", name="Banishment", exact=True)
    second.focus()
    page.keyboard.press("Enter")
    expect(page.locator("[popover]:popover-open")).to_have_count(1)
    expect(page.locator("#mechanical-detail h3")).to_have_text("Banishment")
    page.keyboard.press("Escape")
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
    expect(page.locator(".completed-sheet section").filter(has_text="Life events").locator("ul")).to_be_visible()
    expect(page.locator("#history")).to_contain_text("Aging reductions · STR 2 → 1, DEX 2 → 1, END 2 → 1")
    expect(page.locator("#controls")).to_contain_text("Deceased · Age at death 34")
    expect(page.locator("#controls")).to_contain_text("6 unclaimed benefits")
    expect(page.locator("#saved-character").locator("option:checked")).to_contain_text("(deceased)")
    expect(button("Export lifepath history")).to_be_enabled()
    expect(button("Finish character")).to_have_count(0)
    page.get_by_label("Import JSON").set_input_files(edge_saves["shaman_pending"])
    heading("Career event")
    expect(page.locator("#event-context")).to_contain_text("Demons")
    expect(page.locator(".choice-resolve")).to_contain_text("Success chance 41.7%")
    expect(page.locator(".choice-resolve")).to_contain_text("Success chance 83.3%")
    expect(page.locator("#event-context")).not_to_contain_text("Possible consequences")
    pick("Confirm choice", "Sorcery")
    expect(page.locator("#last-roll")).to_contain_text("83.3%")
    page.get_by_label("Import JSON").set_input_files(edge_saves["shaman_success"])
    expect(page.locator("#last-roll")).to_contain_text("The successful check avoided injury.")
    expect(page.locator("#last-roll")).not_to_contain_text("Make an injury check.")
    expect(page.locator("#history")).not_to_contain_text("Chose Sorcery.")
    page.get_by_label("Import JSON").set_input_files(edge_saves["shaman_injury"])
    expect(page.locator("#event-context")).to_contain_text("Attacked")
    for section in ("#last-roll", "#history"):
        expect(page.locator(section)).to_contain_text("Permanent injury roll 3 · Finger lost.")
        expect(page.locator(section)).not_to_contain_text("Gained Finger lost.")
    injury_id = page.locator("#saved-character").input_value()
    injury_save = browser_document(page, injury_id)
    original_injury = json.loads(edge_saves["shaman_injury"].read_text())
    assert injury_save["journal"] == original_injury["journal"]
    assert injury_save["state"]["log"] == original_injury["state"]["log"]
    assert any(asset["label"] == "Finger lost" for asset in injury_save["state"]["assets"])
    page.get_by_label("Import JSON").set_input_files(edge_saves["shaman_package"])
    heading("Benefit reward")
    expect(page.locator("#last-roll")).to_contain_text("Purchased Shaman equipment package.")
    expect(page.locator("#last-roll")).not_to_contain_text("0 GP")
    page.get_by_label("Import JSON").set_input_files(edge_saves["duel"])
    heading("Career event")
    expect(page.locator("#last-roll")).to_contain_text("Refused the duel · SOC 10 → 9.")
    expect(page.locator("#history")).not_to_contain_text("Chose Refuse.")
    page.get_by_label("Import JSON").set_input_files(edge_saves["shaman_complete"])
    heading("Character complete")
    expand_referee_popover(page, viewport)
    page.get_by_label("Resume", exact=True).select_option(label="Audit character (deceased)")
    heading("The lifepath has ended")
    manage_saved_characters(page, base)
    assert not errors, errors
    context.close()



def inspect_details(page, label, title, *, layout):
    trigger = page.get_by_role("button", name=label, exact=True)
    popover = page.locator("#mechanical-detail")
    heights = page.locator(layout).evaluate("el => el.getBoundingClientRect().height")
    trigger.focus()
    page.keyboard.press("Enter")
    expect(popover).to_be_visible()
    expect(popover.locator("h3")).to_have_text(title)
    expect(popover.get_by_role("button", name="Close details")).to_be_focused()
    assert popover.evaluate("""el => {
      const r = el.getBoundingClientRect();
      return r.left >= 0 && r.right <= innerWidth && r.top >= 0 && r.bottom <= innerHeight;
    }""")
    assert page.locator(layout).evaluate("el => el.getBoundingClientRect().height") == heights
    page.keyboard.press("Escape")
    expect(popover).to_be_hidden()
    expect(trigger).to_be_focused()
    trigger.click()
    trigger.press("Enter")
    expect(popover).to_be_hidden()
    trigger.click()
    page.mouse.click(1, 1)
    expect(popover).to_be_hidden()


def expand_referee_popover(page, viewport):
    page.set_viewport_size({"width": viewport["width"], "height": 460})
    trigger = page.locator(".completed-sheet").get_by_role(
        "button", name="2 remaining trait selections — referee review required", exact=True,
    )
    # Keep the rendered trigger near the lower viewport edge at both widths.
    trigger.evaluate("""el => {
      el.scrollIntoView({block: "end", behavior: "instant"});
      const offset = innerHeight - 38 - el.getBoundingClientRect().bottom;
      el.style.transform = `translateY(${offset}px)`;
      el.focus({preventScroll: true});
    }""")
    anchor = trigger.bounding_box()
    assert anchor["y"] + anchor["height"] > 460 * .9, anchor
    page.keyboard.press("Enter")
    popover = page.locator("#mechanical-detail")
    expect(popover).to_be_visible()
    initial = popover.bounding_box()
    first = popover.locator("details").nth(0)
    first.locator("summary").press("Enter")
    page.wait_for_function("""initial => {
      const rect = document.getElementById("mechanical-detail").getBoundingClientRect();
      return rect.height > initial.height && rect.bottom <= innerHeight && rect.top >= 0;
    }""", arg=initial)
    if viewport["width"] > 840:
        assert initial["y"] + popover.bounding_box()["height"] > 460
    expect(first.locator("summary")).to_be_focused()
    first.get_by_label("Name", exact=True).fill("An unsaved choice")

    second = popover.locator("details").nth(1)
    second.locator("summary").press("Enter")
    notes = second.get_by_label("Description", exact=True)
    notes.fill("Discuss this choice during session zero.")
    assert popover.evaluate("el => el.scrollHeight > el.clientHeight")
    page.wait_for_function("document.getElementById('mechanical-detail').getBoundingClientRect().bottom <= innerHeight")
    expect(notes).to_be_focused()
    first.evaluate("el => el.open = false")
    expect(notes).to_be_focused()
    expect(notes).to_have_value("Discuss this choice during session zero.")
    first.locator("summary").press("Enter")
    expect(first.get_by_label("Name", exact=True)).to_have_value("An unsaved choice")
    second.get_by_role("button", name="Save details", exact=True).click()
    expect(popover).to_be_hidden()
    expect(page.locator("#notice")).to_have_text("Progress saved in this browser.")
    trigger.click()
    reopened = popover.locator("details").nth(1)
    reopened.locator("summary").press("Enter")
    expect(reopened.get_by_label("Description", exact=True)).to_have_value("Discuss this choice during session zero.")
    page.keyboard.press("Escape")
    page.set_viewport_size(viewport)


def manage_saved_characters(page, base):
    manager = page.locator("#character-manager")
    confirmation = page.locator("#confirm-deletion")
    status = page.locator("#character-manager-status")
    search = page.get_by_label("Search characters", exact=True)
    sort = page.get_by_label("Sort by name", exact=True)
    active_key = "soc2-browser-active"

    def button(name, scope=page):
        return scope.get_by_role("button", name=name, exact=True)

    def row(name):
        return manager.locator("li").filter(has=page.get_by_text(name, exact=True))

    def create(name):
        button("New character").click()
        page.get_by_label("Name", exact=True).fill(name)
        start_lifepath(page)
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
        return page.evaluate("async () => (await readBrowserStore('characters', 'getAll')).map(row => row.id)")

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
    assert download.value.suggested_filename == "Noble-Rowan-fantasy-lifepath-character.json"
    backup = json.loads(download.value.path().read_text())
    assert backup["state"]["name"] == "Noble Rowan"
    button("Resume", row("Noble Rowan")).click()
    expect(manager).to_be_hidden()
    expect(page.locator("#summary h3").first).to_have_text("Noble Rowan")

    local_ids = [create(name) for name in ("Alba Local", "Mira Local", "Zed Local")]
    doomed_ids = [create(name) for name in ("Bea Delete", "Rune Delete", "Tara Delete")]
    open_manager()
    search.fill("alba")
    expect(page.locator("#character-count")).to_contain_text("1 matching")
    button("Select all matching", manager).click()
    expect(manager.get_by_role("checkbox", name="Select Alba Local")).to_be_checked()
    search.fill("mira")
    manager.get_by_role("checkbox", name="Select Mira Local").check()
    expect(page.locator("#character-selection")).to_have_text("2 selected")
    button("Permanently delete selected", manager).click()
    button("Delete permanently", confirmation).click()
    expect(status).to_have_text("Permanently deleted 2 characters from this browser.")
    assert not set(local_ids[:2]) & set(snapshot())

    search.fill("zed")
    button("Resume", row("Zed Local")).click()
    expect(page.locator("#summary h3").first).to_have_text("Zed Local")
    other_tab = page.context.new_page()
    try:
        other_tab.goto(f"{base}/soc2")
        expect(other_tab.locator("#summary h3").first).to_have_text("Zed Local")
        open_manager()
        button("Delete permanently", row("Zed Local")).click()
        button("Delete permanently", confirmation).click()
        expect(status).to_contain_text("Permanently deleted 1 character")
        expect(other_tab.locator("#phase-title")).to_have_text("Character setup")
        assert browser_document(page, local_ids[-1]) is None
    finally:
        other_tab.close()
    assert page.evaluate("(key) => localStorage.getItem(key)", active_key) is None
    close_manager()
    page.reload()
    expect(page.locator("#phase-title")).to_have_text("Character setup")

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
    assert browser_document(page, dead_id) is not None
    page.evaluate("(id) => localStorage.setItem('soc2-spell-draft-' + id, '[]')", dead_id)
    button("Delete permanently", dead).click()
    button("Delete permanently", confirmation).click()
    expect(status).to_have_text("Permanently deleted 1 character from this browser.")
    assert browser_document(page, dead_id) is None
    assert dead_id not in snapshot()
    assert page.evaluate("(id) => localStorage.getItem('soc2-spell-draft-' + id)", dead_id) is None
    assert page.evaluate("(key) => localStorage.getItem(key)", active_key) is None
    expect(page.locator("#phase-title")).to_have_text("Character setup")

    search.fill(" delete")
    for name in ("Bea Delete", "Rune Delete", "Tara Delete"):
        manager.get_by_role("checkbox", name=f"Select {name}", exact=True).check()
    button("Permanently delete selected", manager).click()
    expect(confirmation.locator("li")).to_have_count(3)
    # A save updated elsewhere after confirmation opened must survive this attempt.
    other_tab = page.context.new_page()
    try:
        other_tab.goto(f"{base}/soc2")
        updated = other_tab.evaluate("(id) => applyBrowserCommand(id, {"
                                     "revision: 0, action_id: actionId(), "
                                     "action: {kind: 'rename', value: 'Tara Delete Later'}})", doomed_ids[-1])
        assert updated["revision"] == 1
    finally:
        other_tab.close()
    button("Delete permanently", confirmation).click()
    expect(status).to_contain_text("Permanently deleted 2 characters from this browser.")
    expect(status).to_contain_text("changed in another tab")
    assert all(browser_document(page, key) is None for key in doomed_ids[:2])
    assert browser_document(page, doomed_ids[-1]) is not None
    expect(manager.get_by_role("checkbox", name="Select Tara Delete Later")).to_be_checked()
    button("Delete permanently", row("Tara Delete Later")).click()
    button("Delete permanently", confirmation).click()
    expect(status).to_have_text("Permanently deleted 1 character from this browser.")
    expect(button("Permanently delete selected", manager)).to_be_disabled()
    assert browser_document(page, doomed_ids[-1]) is None
    assert browser_document(page, backup["id"]) == backup
    close_manager()
    page.reload()
    expect(page.locator("#phase-title")).to_have_text("Character setup")
    assert not {dead_id, *local_ids, *doomed_ids} & set(snapshot())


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
        shaman = JournalGame(client, faces)
        shaman.act("rename", value="Vision Seeker")
        shaman.setup("Shaman", "Sorcery", scores=(5, 6, 9, 8, 7, 10))
        shaman.train("Sorcery", "Healing")
        shaman.act("event", faces=(6, 6))
        shaman.act("acknowledge")
        shaman.act("continue")
        shaman.train("Sorcery", "Animals")
        shaman.act("event", faces=(2, 3))
        pending = export(shaman, "shaman-pending.json")
        shaman.act("resolve", value="Sorcery")
        shaman.act("roll_step", faces=(2, 3))
        success = export(shaman, "shaman-success.json")
        shaman.act("acknowledge")
        shaman.act("continue")
        shaman.train("Religion", "Survival")
        shaman.act("event", faces=(3, 6))
        shaman.act("resolve", value="Archery")
        shaman.act("roll_step", faces=(1, 1))
        shaman.act("roll_step", faces=(4, 3))
        shaman.act("roll_step", faces=(3,))
        injury = export(shaman, "shaman-injury.json")
        shaman.act("acknowledge")
        shaman.act("retire")
        shaman.act("package")
        package = export(shaman, "shaman-package.json")
        shaman.act("acknowledge")
        while "gold" in shaman.view["actions"]:
            shaman.act("gold", faces=(1,))
            shaman.act("acknowledge")
        shaman.act("defer_traits")
        allowance = shaman.view["derived"]["spell_allowance"]
        shaman.act("spells_batch", spells=shaman.view["actions"]["spell"][:allowance])
        shaman.act("finalize")
        app.dependency_overrides[get_rules_version] = lambda: "human-4"
        try:
            legacy = JournalGame(client, faces, options={"generation": "rolled", "cap_three": True})
        finally:
            del app.dependency_overrides[get_rules_version]
        legacy.act("roll_stats", faces=(2, 3, 3, 3, 3, 4, 4, 4, 4, 5, 5, 5))
        legacy.setup("Barbarian", "Melee")
        legacy_path = export(legacy, "legacy-options.json")
        duel = JournalGame(client, faces)
        duel.act("rename", value="Courtier")
        duel.setup("Noble", "Melee")
        duel.train("Govern", "Riding")
        duel.act("event", faces=(2, 3))
        duel.act("resolve", value="Refuse")
        halfling = JournalGame(client, faces, name="Halfling aging fixture", species="halfling", options={"generation": "points"})
        halfling.act("assign", scores=[7, 7, 3, 8, 9, 8])
        halfling.act("enter", value="Halfling")
        halfling.act("service", value="Sneak")
        for index in range(4):
            if index:
                halfling.act("continue")
            halfling.train(*(("Scout", "Animals") if index < 3 else ("Scout",)))
            halfling.act("event", faces=(6, 6))
            halfling.act("acknowledge")
        aging_path = export(halfling, "halfling-aging.json")
        dwarf = JournalGame(client, faces, name="Browser Dwarf", species="dwarf")
        dwarf.act("assign", scores=[5, 6, 7, 8, 9, 10])
        dwarf_career = export(dwarf, "dwarf-career.json")
        dwarf = JournalGame(client, faces, name="Browser Dwarf Sorcerer", species="dwarf",
                            options={"nonhuman_human_careers": True})
        dwarf.act("assign", scores=[5, 6, 7, 8, 9, 10])
        dwarf.act("enter", value="Sorcerer")
        dwarf.act("service", value="Alchemy")
        dwarf.train("Artifice", "Insight")
        dwarf.act("event", faces=(6, 6))
        dwarf.act("acknowledge")
        dwarf.act("retire")
        dwarf_retired = export(dwarf, "dwarf-retired.json")
        revenant = JournalGame(client, faces, name="Browser Revenant", species="revenant")
        revenant.act("assign", scores=[10, 8, 6, 9, 7, 5])
        revenant.act("enter", value="Soldier")
        revenant.act("service", value="Athletics")
        revenant.train("Athletics", "Archery")
        revenant.act("event", faces=(1, 1))
        revenant.act("roll_step", faces=(3, 4))
        revenant.act("acknowledge")
        revenant.act("retire")
        revenant.act("package")
        revenant.act("acknowledge")
        return {"dwarf_career": dwarf_career, "dwarf_retired": dwarf_retired,
                "revenant_retired": export(revenant, "revenant-retired.json"),
                "legacy_options": legacy_path, "halfling_aging": aging_path, "potion": export(potion, "potion.json"), "dead": export(dead, "dead.json"),
                "duel": export(duel, "duel.json"), "shaman_pending": pending, "shaman_success": success,
                "shaman_injury": injury, "shaman_package": package,
                "shaman_complete": export(shaman, "shaman-complete.json")}


def exercise_settings(browser, base, viewport, screenshots, legacy_save):
    """Cover settings persistence and the optional lifepath with live browser actions."""
    context = browser.new_context(viewport=viewport)
    page = context.new_page()
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    context.route("**/*", lambda route: route.continue_() if route.request.url.startswith(base) else route.abort())
    settings = {
        "Generation method": "points", "Skill training": "roll", "Term length": "2d3",
        "Limit starting skills to level 3": "true", "Allow career switching": "true",
        "Career-switch benefit penalty": "old", "Determine career ranks": "true",
        "Allow campaign skill packages": "true",
    }
    def button(label):
        return page.get_by_role("button", name=label, exact=True)

    def heading(text):
        expect(page.locator("#phase-title")).to_have_text(text)

    def pick(label, confirm):
        page.locator("#controls").get_by_role("radio", name=label, exact=True).check()
        button(confirm).click()

    def capture(name, *, mobile=False):
        if screenshots and (viewport["width"] > 840 or mobile):
            screenshot = screenshots / f"{name}.png"
            page.screenshot(path=screenshot, animations="disabled")

    assert page.goto(f"{base}/soc2").ok
    name_field = page.get_by_label("Name", exact=True)
    name_field.fill("Talia")
    page.get_by_role("link", name="Generation settings", exact=True).click()
    expect(page.get_by_role("heading", name="Character Generation Settings", exact=True)).to_be_visible()
    term = page.get_by_label("Term length", exact=True)
    term.select_option("d6")
    expect(term.locator("xpath=ancestor::div[contains(@class, 'settings-field')]")).to_contain_text("Core Rulebook · optional rule")
    penalty = page.get_by_label("Career-switch benefit penalty", exact=True)
    expect(penalty).to_be_disabled()
    for label, value in settings.items():
        field = page.get_by_label(label, exact=True)
        if value == "true":
            label_text = page.locator(".settings-toggle").get_by_text(label, exact=True)
            expect(field).not_to_be_checked()
            label_text.click()
            expect(field).to_be_checked()
            expect(label_text).to_have_text(label)
        else:
            field.select_option(value)
    switching = page.get_by_role("checkbox", name="Allow career switching", exact=True)
    switching_label = page.locator(".settings-toggle").get_by_text("Allow career switching", exact=True)
    switching_label.click()
    expect(switching).not_to_be_checked()
    expect(switching_label).to_have_text("Allow career switching")
    expect(penalty).to_be_disabled()
    expect(penalty).to_have_value("old")
    switching_label.click()
    expect(switching).to_be_checked()
    expect(penalty).to_be_enabled()
    button("Save settings").click()
    expect(page.get_by_role("status")).to_have_text("Settings saved.")
    page.reload()
    for label, value in settings.items():
        field = page.get_by_label(label, exact=True)
        if value == "true":
            expect(field).to_be_checked()
        else:
            expect(field).to_have_value(value)
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    assert page.locator(".generation-settings").evaluate(
        "node => Math.abs(node.getBoundingClientRect().left - (innerWidth - node.getBoundingClientRect().right)) < 20")
    assert penalty.evaluate("""node => {
        const context = document.createElement('canvas').getContext('2d');
        context.font = getComputedStyle(node).font;
        return [...node.options].every(option => context.measureText(option.text).width + 25 <= node.clientWidth);
    }""")
    if viewport["width"] > 840:
        assert page.locator(".settings-field select").evaluate_all("""nodes => {
            const pairs = [nodes.slice(1, 3), nodes.slice(-1)];
            return pairs.every(row => new Set(row.map(x => x.getBoundingClientRect().top)).size === 1);
        }""")
    if screenshots and viewport["width"] > 840:
        page.set_viewport_size({"width": viewport["width"], "height": 1260})
    capture("settings-desktop" if viewport["width"] > 840 else "settings-mobile", mobile=True)
    page.set_viewport_size(viewport)
    page.get_by_role("link", name="Back to character generator", exact=True).click()
    expect(page.locator("#controls")).to_contain_text("42-Point Allocation")
    expect(name_field).to_have_value("Talia")
    button("Adjust generation settings").click()
    button("Save settings").click()
    expect(name_field).to_have_value("Talia")
    start_lifepath(page)
    heading("Allocate characteristic points")
    allocation = page.locator("#controls").get_by_role("status")
    strength = page.get_by_label("STR", exact=True)
    plus = button("Increase STR")
    minus = button("Decrease STR")
    confirm_points = button("Confirm characteristics")
    expect(plus).to_be_enabled()
    expect(confirm_points).to_be_enabled()
    expect(page.locator(".allocation-derived")).to_contain_text("Stamina 7 · Lifeblood 14 · Total skill capacity 14")
    for _ in range(2):
        plus.click()
    expect(allocation).to_have_text("44 / 42 allocated · 2 points over budget")
    expect(page.locator(".allocation-over-budget")).to_have_count(1)
    expect(confirm_points).to_be_disabled()
    for _ in range(3):
        plus.click()
    expect(strength).to_have_value("12")
    expect(plus).to_be_disabled()
    strength.fill("3")
    minus.click()
    expect(strength).to_have_value("2")
    expect(minus).to_be_disabled()
    strength.fill("5")
    expect(allocation).to_have_text("40 / 42 allocated · 2 points remaining")
    expect(confirm_points).to_be_disabled()
    for invalid in ("1", "13", "7.5", ""):
        strength.fill(invalid)
        expect(strength).to_have_attribute("aria-invalid", "true")
        expect(confirm_points).to_be_disabled()
    button("Reset allocation").click()
    expect(strength).to_have_value("7")
    expect(allocation).to_have_text("42 / 42 allocated · Allocation complete")
    expect(confirm_points).to_be_enabled()
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    for stat, score in zip(("STR", "DEX", "END", "INT", "EDU", "SOC"), (5, 6, 8, 7, 6, 10)):
        page.get_by_label(stat, exact=True).fill(str(score))
    expect(allocation).to_have_text("42 / 42 allocated · Allocation complete")
    expect(page.locator(".allocation-derived")).to_contain_text("Stamina 8 · Lifeblood 16 · Total skill capacity 13")
    expect(page.locator(".allocation-eligibility")).to_contain_text("Noble · Eligible")
    expect(page.locator(".allocation-eligibility")).to_contain_text("Sorcerer · Needs INT 8+")
    if viewport["width"] > 840:
        page.set_viewport_size({"width": 1740, "height": viewport["height"]})
        assert page.locator(".points-grid").evaluate("el => getComputedStyle(el).gridTemplateColumns.split(' ').length") == 6
    capture("point-allocation" if viewport["width"] > 840 else "point-allocation-mobile", mobile=True)
    page.set_viewport_size(viewport)
    button("Confirm characteristics").click()
    page.get_by_role("group", name="Peasantry", exact=True).get_by_role("radio", name="Athletics").check()
    button("Confirm background").click()
    page.locator('[data-career="barbarian"]').click()
    button("Confirm career").click()
    heading("Roll a Service skill")
    service = page.get_by_role("table", name="Service table")
    expect(service.get_by_role("columnheader")).to_have_text(["Roll", "Skill", "Result"])
    initial_rows = service.locator("tbody tr")
    expect(initial_rows.locator("td:first-child")).to_have_text(["1", "2", "3", "4", "5", "6"])
    expect(initial_rows.locator("td:nth-child(2)")).to_have_text(
        ["Animals", "Melee", "Archery", "Riding", "Athletics", "Survival"])
    expect(initial_rows.nth(1).locator(".training-result")).to_have_text("0 → 1")
    expect(initial_rows.nth(4).locator(".training-reroll")).to_have_text("Already known at level 1 — reroll")
    button("Roll initial Service skill").click()
    expect(page.locator("#last-roll")).to_contain_text("Initial Service roll 5 · Athletics already known")
    page.reload()
    heading("Roll a Service skill")
    expect(page.locator("#last-roll")).to_contain_text("Initial Service roll 5")
    button("Roll initial Service skill").click()
    heading("Train for this term")
    expect(page.locator("#last-roll")).to_contain_text("Initial Service roll 6 · Gained Survival 1")
    expect(page.locator("#controls").get_by_role("radio", name="Advanced Education", exact=True)).to_have_count(0)
    specialist = page.locator("#controls").locator("article").filter(has_text="Specialist")
    expect(specialist.locator("li").first).to_contain_text("Survival")
    expect(specialist.locator("li")).to_have_count(6)
    expect(button("Choose a training table")).to_be_disabled()
    capture("rolled-training")
    pick("Specialist", "Roll on Specialist Table")
    expect(page.locator("#last-roll")).to_contain_text("Survival 1 → 2")
    pick("STR", "Improve characteristic")
    button("Roll career event").click()
    heading("Career event")
    expect(page.locator("#explanation")).to_contain_text("rolls the term length")
    button("Acknowledge event").click()
    heading("Term complete")
    expect(page.locator("#term-context")).to_contain_text("Barbarian · Term 1 · Ages 14–17")
    expect(page.locator("#controls [data-career]")).to_have_count(0)
    button("Switch career").click()
    page.locator('[data-career="scholar"]').click()
    expect(button("Confirm career switch")).to_be_disabled()
    expect(page.locator('[data-career="scholar"]')).to_contain_text("Requires EDU 8+")
    page.locator('[data-career="noble"]').click()
    preview = page.locator(".selected-career")
    expect(preview).to_contain_text("Leave Barbarian and enter Noble.")
    expect(preview).to_contain_text("Deduct 1 benefit from Barbarian.")
    expect(preview).to_contain_text("one new Noble Service skill at level 0")
    expect(preview).to_contain_text("costs 1 benefit from this career")
    expect(preview).to_contain_text("one package per distinct career")
    expect(preview).to_contain_text("Includes 81 GP.")
    expect(preview.locator(".package-items")).to_contain_text("Plate armor")
    capture("career-switch-preview")
    if screenshots and viewport["width"] > 840:
        button("Confirm career switch").scroll_into_view_if_needed()
        capture("career-switch-confirmation")
    before_switch = browser_document(page)
    top_cancel = page.locator("#controls > button").filter(has_text="Cancel career switch")
    bottom_cancel = preview.get_by_role("button", name="Cancel career switch", exact=True)
    for cancel in (top_cancel, bottom_cancel):
        cancel.click()
        heading("Term complete")
        expect(page.locator("#controls [data-career]")).to_have_count(0)
        assert browser_document(page) == before_switch
        button("Switch career").click()
        page.locator('[data-career="noble"]').click()
    button("Confirm career switch").click()
    heading("New career Service skill")
    expect(page.locator("#summary")).to_contain_text("Noble (active career)")
    expect(page.locator("#summary")).to_contain_text("Term 2 in progress · Started at age 17")
    def verify_switch_log(heading_text):
        term_two = page.locator("#history h3").filter(has_text="Career term 2 ·")
        expect(term_two).to_have_text([heading_text])
        items = term_two.locator("xpath=following-sibling::ol[1]").locator("li")
        expect(items.nth(0)).to_have_text("Switched from Barbarian to Noble.")
        expect(items.nth(1)).to_have_text("Earned 1 Noble benefit for the term.")
        expect(items.nth(2)).to_have_text("Career switch cost · Barbarian −1 benefit.")

    verify_switch_log("Career term 2 · Noble · Age 17")
    switched = browser_document(page)
    assert switched["journal"][:-1] == before_switch["journal"]
    assert switched["journal"][-1]["dice"] == []
    switch_record, _, deduction_record = switched["state"]["log"][-3:]
    assert (switch_record["text"], switch_record["term"]) == ("Switched to Noble.", 1)
    assert (deduction_record["career"], deduction_record["term"]) == ("barbarian", 2)
    imported = page.request.post(f"{base}/api/soc2/import", data=switched)
    assert imported.ok and imported.json()["state"] == switched["state"]

    new_rows = service.locator("tbody tr")
    expect(new_rows.locator("td:nth-child(2)")).to_have_text(
        ["Riding", "Carousing", "Govern", "Leadership", "Melee", "Archery"])
    expect(new_rows.nth(0).locator(".training-reroll")).to_have_text("Already known at level 0 — reroll")
    expect(new_rows.nth(2).locator(".training-result")).to_have_text("Untrained → 0")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.reload()
    heading("New career Service skill")
    verify_switch_log("Career term 2 · Noble · Age 17")
    button("Roll new career Service skill").click()
    expect(page.locator("#last-roll")).to_contain_text("New career Service roll 1 · Riding already known")
    heading("New career Service skill")
    button("Roll new career Service skill").click()
    heading("Train for this term")
    expect(page.locator("#last-roll")).to_contain_text("Govern 0")
    pick("Service", "Roll on Service Table")
    expect(page.locator("#last-roll")).to_contain_text("Gained Govern 1")
    pick("Specialist", "Roll on Specialist Table")
    heading("Roll a career event")
    button("Roll career event").click()
    button("Acknowledge event").click()
    heading("Term complete")
    expect(page.locator("#term-context")).to_contain_text("Noble · Term 2 · Ages 17–22")
    verify_switch_log("Career term 2 · Noble · Ages 17–22")
    expect(page.locator("#event-context")).to_contain_text("Switched from Barbarian to Noble.")
    expect(page.locator("#event-context")).to_contain_text("Career switch cost · Barbarian −1 benefit.")
    page.reload()
    heading("Term complete")
    verify_switch_log("Career term 2 · Noble · Ages 17–22")
    button("Retire").click()
    heading("Spend retirement benefits")
    def pool(name):
        return page.get_by_role("group", name="Retirement benefit pools").get_by_role("button", name=name)
    pool("Noble").click()
    expect(page.locator("#controls")).to_contain_text("Spend from Noble")
    page.locator('[data-benefit-mode="gold"]').click()
    expect(page.locator("#benefit-details")).to_contain_text("1000 GP")
    capture("retirement-by-career")
    pool("Barbarian").click()
    expect(page.locator("#controls")).to_contain_text("Spend from Barbarian")
    expect(page.locator("#benefit-details")).to_have_count(0)
    pool("Noble").click()
    page.locator('[data-benefit-mode="package"]').click()
    expect(page.locator("#benefit-details")).to_contain_text("Spend 1 Noble benefit")
    button("Confirm: Buy equipment package").click()
    button("Acknowledge reward").click()
    expect(pool("Noble")).to_be_disabled()
    expect(pool("Noble")).to_contain_text("Equipment package purchased")
    expect(page.locator("#controls")).to_contain_text("Spend from Barbarian")
    page.locator('[data-benefit-mode="package"]').click()
    expect(page.locator("#benefit-details")).to_contain_text("Spend 1 Barbarian benefit")
    button("Confirm: Buy equipment package").click()
    button("Acknowledge reward").click()
    page.locator('[data-benefit-mode="gold"]').click()
    button("Confirm: Roll gold").click()
    button("Acknowledge reward").click()
    heading("Campaign skill package")
    pick("Military", "Choose package")
    battle = page.locator("#controls").get_by_role("radio", name="Battle", exact=True)
    expect(battle).to_be_enabled()
    archery = page.get_by_role("radio", name="Archery", exact=True).locator("xpath=ancestor::article")
    scope = "Use bows and crossbows, including primitive firearms in higher-tech settings."
    expect(archery).to_contain_text(scope)
    archery.get_by_role("button", name="Details for Archery").click()
    detail = page.locator("#mechanical-detail")
    expect(detail.locator("p").first).to_have_text(scope)
    expect(detail).to_contain_text("Archery/STR 6+")
    expect(detail).to_contain_text("Archery/DEX 12+")
    expect(detail).to_contain_text("Core rulebook · p. 18")
    expect(archery.get_by_role("radio")).not_to_be_checked()
    page.keyboard.press("Escape")
    button("Change Package").click()
    pick("Exploration", "Choose package")
    expect(page.locator("#controls").get_by_role("radio", name="Survival", exact=True)).to_be_disabled()
    expect(page.locator("#controls input[type=radio]")).to_have_count(5)
    assert page.locator("#controls input[type=radio]").evaluate_all(
        "entries => entries.map(entry => entry.value)"
    ) == ["Craft", "Natural Philosophy", "Riding", "Scout", "Survival"]
    capture("campaign-package")
    riding_card = page.get_by_role("radio", name="Riding", exact=True).locator("xpath=ancestor::article")
    expect(riding_card).to_contain_text("0 → 1")
    riding_card.get_by_role("button", name="Details for Riding").click()
    expect(page.locator("#mechanical-detail")).to_contain_text("Core rulebook · p. 21")
    expect(riding_card.get_by_role("radio")).not_to_be_checked()
    page.keyboard.press("Escape")
    pick("Riding", "Gain package skill")
    page.get_by_role("checkbox", name="Thrower", exact=True).check()
    button("Confirm Selected Traits").click()
    button("Finish character").click()
    heading("Character complete")
    expect(page.locator(".career-sheet")).to_contain_text("1 term · 3 years served")
    expect(page.locator(".career-sheet")).to_contain_text("1 term · 5 years served")
    expect(page.locator(".career-sheet")).to_contain_text("Jarl · Rank details")
    expect(page.locator(".career-sheet")).to_contain_text("Legate · Rank details")
    button("Jarl · Rank details").click()
    expect(page.locator("#mechanical-detail")).to_contain_text("Rank modifier roll")
    expect(page.locator("#mechanical-detail")).to_contain_text("3 + 4 = 7")
    capture("career-ranks")
    page.keyboard.press("Escape")
    expect(page.locator("#history")).to_contain_text("Term length (2d3) · 1 + 2 = 3 years")
    expect(page.locator("#history")).to_contain_text("Exploration campaign package · Riding 0 → 1")
    expect(page.locator("#history")).to_contain_text("Barbarian gold roll 1")
    original_id = page.locator("#saved-character").input_value()
    original = browser_document(page, original_id)
    assert original["state"]["options"]["term_length"] == "2d3"
    assert original["state"]["campaign_skill"] == "Riding"

    button("New character").click()
    button("Adjust generation settings").click()
    dialog = page.locator("#generation-settings-dialog")
    dialog.get_by_label("Generation method", exact=True).select_option("rolled")
    button("Save settings").click()
    expect(dialog).to_be_hidden()
    expect(page.locator("#controls")).to_contain_text("Random")
    page.locator("#controls").get_by_label("Name", exact=True).fill("Tomas")
    start_lifepath(page)
    button("Roll characteristics").click()
    heading("Assign characteristics")
    rolled = page.locator("#last-roll .assignment-rolls span")
    expect(rolled).to_have_count(6)
    base_rolls = rolled.all_text_contents()
    for species in ("Elf", "Human"):
        button("Change Species").click()
        page.get_by_role("radio", name=species, exact=True).check()
        button("Confirm species change").click()
        heading("Assign characteristics")
        expect(rolled).to_have_text(base_rolls)
        expect(button("Roll characteristics")).to_have_count(0)
    assert browser_document(page, original_id) == original
    page.locator("#import-character").set_input_files(legacy_save)
    expect(page.locator("#summary > h3").first).to_have_text("Audit character")
    saved_settings = page.locator("#summary").locator("details").filter(has_text="Generation settings used")
    saved_settings.locator("summary").click()
    expect(saved_settings).to_contain_text("Random")
    expect(saved_settings).to_contain_text("Enabled")
    expect(saved_settings).to_contain_text("Fixed 4 years")
    expect(saved_settings.get_by_text("Legacy default inferred", exact=True)).to_have_count(5)
    assert not errors, errors
    context.close()


def exercise_species(browser, base, viewport, directory, aging_path, screenshots=None):
    context = browser.new_context(viewport=viewport)
    page = context.new_page()
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    context.route("**/*", lambda route: route.continue_() if route.request.url.startswith(base) else route.abort())

    def button(label):
        return page.get_by_role("button", name=label, exact=True)

    def heading(text):
        expect(page.locator("#phase-title")).to_have_text(text)

    def choose(label, confirm):
        page.locator("#controls").get_by_role("radio", name=label, exact=True).first.check()
        button(confirm).click()

    def capture(name):
        if screenshots:
            page.screenshot(path=screenshots / f"{name}-{viewport['width']}.png", animations="disabled")

    # The initial draft is browser-only until the player confirms the species.
    created = []
    page.on("request", lambda request: created.append(request.url)
            if request.method == "POST" and request.url == f"{base}/api/soc2/local/characters" else None)
    assert page.goto(f"{base}/soc2").ok
    heading("Character setup")
    species = page.locator(".species-picker")
    expect(species).to_have_count(0)
    name = page.get_by_label("Name", exact=True)
    name.fill("Browser Centaur")
    expect(page.locator("#generation-settings-review")).to_contain_text("Fixed Array")
    button("Adjust generation settings").click()
    dialog = page.locator("#generation-settings-dialog")
    permission = dialog.get_by_role("checkbox", name="Allow non-human characters to pursue human careers")
    expect(permission).not_to_be_checked()
    permission.check()
    dialog.get_by_role("checkbox", name="Determine career ranks").check()
    button("Save settings").click()
    expect(name).to_have_value("Browser Centaur")
    stage = page.locator(".stage")
    if screenshots and viewport["width"] > 840:
        page.set_viewport_size({"width": viewport["width"], "height": 1220})
        stage.evaluate("(stage) => { stage.scrollTop = 0; }")
    capture("character-setup")
    if screenshots and viewport["width"] > 840:
        page.set_viewport_size(viewport)
    button("Continue to species selection").click()
    heading("Choose a species")
    if viewport["width"] > 840:
        assert stage.evaluate("(stage) => stage.scrollTop") == 0
    expect(name).to_have_count(0)
    expect(page.locator("#generation-settings-review")).to_have_count(0)
    expect(species.get_by_role("radio", name="Human", exact=True)).to_be_checked()
    ordered_species = [
        "human", "antediluvian", "centaur", "draconid", "dwarf", "elf", "geckofolk", "gnome",
        "goblin", "halfling", "insectoid", "revenant", "troll",
    ]

    def check_species_order():
        assert species.locator("[data-species]").evaluate_all(
            "(cards) => cards.map((card) => card.dataset.species)"
        ) == ordered_species

    check_species_order()
    capture("species-picker")
    dwarf = species.locator('[data-species="dwarf"]')
    dwarf.get_by_role("button", name="Details for Dwarf").click()
    expect(page.locator("#mechanical-detail")).to_contain_text("Core rulebook · p. 80")
    expect(page.locator("#mechanical-detail")).to_contain_text("cannot learn Sorcery")
    expect(page.locator("#mechanical-detail .species-ability-detail strong").first).to_be_visible()
    assert page.locator("#mechanical-detail").evaluate(
        "(el) => { const box = el.getBoundingClientRect(); return box.left >= 0 && box.right <= innerWidth && box.bottom <= innerHeight; }"
    )
    capture("dwarf-details")
    expect(dwarf.get_by_role("radio")).not_to_be_checked()
    expect(species.get_by_role("radio", name="Human", exact=True)).to_be_checked()
    page.keyboard.press("Escape")
    species.locator('[data-species="centaur"] > p').first.click()
    expect(species.get_by_role("radio", name="Centaur", exact=True)).to_be_checked()
    page.reload()
    expect(species.get_by_role("radio", name="Centaur", exact=True)).to_be_checked()
    check_species_order()
    button("Back to character setup").click()
    heading("Character setup")
    expect(name).to_have_value("Browser Centaur")
    if viewport["width"] > 840:
        assert stage.evaluate("(stage) => stage.scrollTop") == 0
    button("Continue to species selection").click()
    expect(species.get_by_role("radio", name="Centaur", exact=True)).to_be_checked()
    assert created == []
    button("Confirm species and begin lifepath").click()
    heading("Roll species adjustments")
    assert len(created) == 1
    if viewport["width"] > 840:
        assert stage.evaluate("(stage) => stage.scrollTop") == 0
    button("Roll Centaur adjustments").click()
    heading("Assign characteristics")
    expect(page.locator('[data-stat="STR"]')).to_contain_text("5 +6 → 11")
    expect(page.locator('[data-stat="END"]')).to_contain_text("7 +4 → 11")
    expect(species).to_have_count(0)
    page.locator('[data-stat="STR"]').click()
    page.locator('[data-stat="EDU"]').click()
    expect(page.locator('[data-stat="STR"]')).to_contain_text("9 +6 → 15")
    page.reload()
    heading("Assign characteristics")
    expect(page.locator('[data-stat="STR"]')).to_contain_text("9 +6 → 15")
    button("Change Species").click()
    heading("Change species")
    check_species_order()
    expect(species.locator('[data-species="centaur"]')).to_contain_text("STR +6 (rolled)")
    expect(species.locator('[data-species="centaur"]')).to_contain_text("END +4 (rolled)")
    expect(button("Confirm species change")).to_be_disabled()
    species.get_by_role("radio", name="Human", exact=True).check()
    button("Confirm species change").click()
    expect(page.locator('[data-stat="STR"]')).to_contain_text("9")
    button("Change Species").click()
    species.get_by_role("radio", name="Centaur", exact=True).check()
    button("Confirm species change").click()
    expect(page.locator('[data-stat="STR"]')).to_contain_text("9 +6 → 15")
    expect(page.locator('[data-stat="END"]')).to_contain_text("7 +4 → 11")
    expect(button("Roll Centaur adjustments")).to_have_count(0)
    expect(page.locator("#controls")).to_contain_text("Stamina 11 · Lifeblood 22")
    page.get_by_role("button", name="Reset assignment").click()
    expect(page.locator('[data-stat="STR"]')).to_contain_text("5 +6 → 11")
    capture("centaur-assignment")
    button("Confirm characteristics").click()
    heading("Choose a career")
    button("Return to characteristic assignment").click()
    expect(page.locator('[data-stat="STR"]')).to_contain_text("5 +6 → 11")
    button("Change Species").click()
    species.get_by_role("radio", name="Human", exact=True).check()
    button("Confirm species change").click()
    button("Change Species").click()
    species.get_by_role("radio", name="Centaur", exact=True).check()
    button("Confirm species change").click()
    button("Confirm characteristics").click()
    expect(page.locator("#history").get_by_text("Species: Centaur.", exact=True)).to_have_count(1)
    expect(page.locator("#history").get_by_text("Species: Human.", exact=True)).to_have_count(0)
    expect(page.locator("#history").get_by_text("Centaur adjustments · STR +6 · DEX −2 · END +4.")).to_have_count(1)
    expect(page.locator("#history").get_by_text("Assigned base characteristics", exact=False)).to_have_count(1)
    expect(page.locator("#controls [data-career]")).to_have_count(13)
    expect(page.locator("#controls [data-career]").first).to_have_attribute("data-career", "centaur")
    if viewport["width"] == 1280:
        for width in (1280, 960):
            page.set_viewport_size({"width": width, "height": viewport["height"]})
            measures = page.locator("main.layout").evaluate("""(layout) => {
                const panels = Array.from(layout.children);
                const widths = panels.map(panel => panel.getBoundingClientRect().width);
                const combined = widths.reduce((sum, width) => sum + width);
                return {
                    fractions: widths.map(width => width / combined),
                    equalHeights: new Set(panels.map(panel => panel.clientHeight)).size === 1,
                    independent: panels.every(panel => getComputedStyle(panel).overflowY === "auto"),
                    fits: panels.every(panel => panel.scrollWidth <= panel.clientWidth + 1),
                };
            }""")
            assert all(abs(actual - target) < 0.025 for actual, target in zip(measures["fractions"], (0.2, 0.6, 0.2)))
            assert measures["equalHeights"] and measures["independent"] and measures["fits"], measures
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.set_viewport_size(viewport)
    page.locator('[data-career="noble"]').click()
    expect(button("Confirm career")).to_be_enabled()
    page.locator('[data-career="centaur"]').click()
    expect(page.locator(".selected-career")).to_contain_text("Barding")
    expect(page.locator(".selected-career")).to_contain_text("50 GP")
    capture("centaur-preview")
    button("Confirm career").click()
    def athletics_card(kind, level):
        card = page.locator(f".choice-{kind} article").filter(
            has=page.get_by_role("radio", name="Athletics", exact=True)).first
        expect(card).to_contain_text(f"{level} → {level + 1}")
        expect(card).to_contain_text("Perform physical feats such as climbing, running, balancing and throwing.")
        expect(card).to_contain_text(f"Stamina {11 + level} → {12 + level}; Lifeblood {22 + 2 * level} → {24 + 2 * level}.")
        return card

    service = athletics_card("service", 0)
    service.get_by_role("button", name="Details for Athletics").click()
    expect(page.locator("#mechanical-detail")).to_contain_text("Each level adds 1 Stamina and 2 Lifeblood.")
    expect(page.locator("#mechanical-detail")).to_contain_text("Core rulebook · pp. 18, 26, 55, 119")
    expect(service.get_by_role("radio")).not_to_be_checked()
    page.keyboard.press("Escape")
    choose("Athletics", "Train Service skill")
    training = athletics_card("train", 1)
    training.scroll_into_view_if_needed()
    capture("athletics-training")
    choose("STR", "Improve characteristic")
    choose("Archery", "Improve skill")
    button("Roll career event").click()
    expect(page.locator("#event-context")).to_contain_text("Travel")
    athletics_card("resolve", 1)
    page.reload()
    choose("Language", "Confirm choice")
    button("Acknowledge event").click()
    heading("Term complete")
    expect(page.locator("#event-context")).to_contain_text("Travel · Gained an additional language.")
    expect(page.locator("#history")).to_contain_text("Travel · Gained an additional language.")
    button("Retire").click()
    page.locator('[data-benefit-mode="exchange"]').click()
    athletics_card("exchange", 1)
    page.locator('[data-benefit-mode="package"]').click()
    expect(page.locator("#benefit-details")).to_contain_text("50 GP")
    expect(page.locator("#benefit-details")).to_contain_text("referee-approved")
    capture("centaur-allowance")
    button("Confirm: Claim starting equipment allowance").click()
    expect(page.locator("#last-roll")).to_contain_text("Centaur starting equipment allowance")
    expect(page.locator("#summary").get_by_text("0 GP", exact=True)).to_be_visible()
    button("Acknowledge reward").click()
    page.locator('[data-benefit-mode="gold"]').click()
    button("Confirm: Roll gold").click()
    button("Acknowledge reward").click()
    button("Finish character").click()
    heading("Character complete")
    expect(page.locator(".career-sheet")).to_contain_text("no printed rank table")
    expect(page.locator("#controls")).to_contain_text("Species abilities")
    expect(page.locator("#controls")).to_contain_text("Standard species language: Centaur")
    expect(page.locator("#controls")).to_contain_text("Event-granted language")
    expect(page.locator("#controls")).to_contain_text("Centaur starting equipment allowance")
    if screenshots:
        page.locator("#controls").get_by_text("Centaur starting equipment allowance", exact=False).scroll_into_view_if_needed()
    capture("centaur-sheet")

    with page.expect_download() as download:
        button("Export JSON").click()
    portable = directory / f"centaur-{viewport['width']}.json"
    download.value.save_as(portable)
    original = json.loads(portable.read_text())
    page.locator("#import-character").set_input_files(portable)
    expect(page.locator("#saved-character")).not_to_have_value(original["id"])
    heading("Character complete")
    page.reload()
    heading("Character complete")
    expect(page.locator("#controls")).to_contain_text("Centaur starting equipment allowance")
    expect(page.locator("#history")).to_contain_text("Centaur adjustments · STR +6 · DEX −2 · END +4.")
    imported_id = page.locator("#saved-character").input_value()
    imported = browser_document(page, imported_id)
    assert imported_id != original["id"] and imported == {**original, "id": imported_id}
    button("Manage characters").click()
    expect(page.locator("#character-list")).to_contain_text("Browser Centaur")
    expect(page.locator("#character-list")).to_contain_text("Centaur · Centaur")
    page.keyboard.press("Escape")

    page.locator("#import-character").set_input_files(aging_path)
    heading("Aging")
    expect(page.locator("#last-roll")).to_contain_text("4 completed terms")
    button("Roll aging").click()
    heading("Aging Crisis")
    expect(page.locator("#last-roll")).to_contain_text("END reached zero")
    button("Roll aging crisis").click()
    button("Acknowledge aging").click()
    heading("Term complete")
    expect(page.locator("#explanation")).to_contain_text("must retire")
    assert not errors, errors
    context.close()


def exercise_species_retirement(browser, base, viewport, directory, saves, screenshots):
    context = browser.new_context(viewport=viewport)
    page = context.new_page()
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    context.route("**/*", lambda route: route.continue_() if route.request.url.startswith(base) else route.abort())

    def button(label):
        return page.get_by_role("button", name=label, exact=True)

    def heading(text):
        expect(page.locator("#phase-title")).to_have_text(text)

    def capture(name):
        if screenshots:
            page.screenshot(path=screenshots / f"{name}-{viewport['width']}.png", animations="disabled")

    def round_trip(name):
        with page.expect_download() as download:
            button("Export JSON").click()
        portable = directory / f"{name}-{viewport['width']}.json"
        download.value.save_as(portable)
        original = json.loads(portable.read_text())
        page.locator("#import-character").set_input_files(portable)
        expect(page.locator("#saved-character")).not_to_have_value(original["id"])
        heading("Character complete")
        page.reload()
        heading("Character complete")
        imported_id = page.locator("#saved-character").input_value()
        imported = browser_document(page, imported_id)
        assert imported_id != original["id"]
        assert imported == {**original, "id": imported_id}
        return imported["state"]

    assert page.goto(f"{base}/soc2").ok
    page.locator("#import-character").set_input_files(saves["dwarf_career"])
    heading("Choose a career")
    expect(page.locator("#controls [data-career]")).to_have_count(1)
    expect(page.locator(".selected-career")).to_contain_text("Available to Dwarf characters.")
    expect(page.locator(".selected-career")).to_contain_text("150 GP")
    expect(button("Confirm career")).to_be_enabled()
    capture("dwarf-career")
    button("Confirm career").click()
    expect(page.get_by_role("button", name="Train Service skill", exact=True)).to_be_disabled()

    page.locator("#import-character").set_input_files(saves["dwarf_retired"])
    expect(page.locator("#summary")).not_to_contain_text("Dwarven spellcasting")
    page.locator('[data-benefit-mode="material"]').click()
    button("Confirm: Roll material benefit").click()
    button("Acknowledge reward").click()
    page.locator('[data-benefit-mode="gold"]').click()
    button("Confirm: Roll gold").click()
    button("Acknowledge reward").click()
    expect(page.locator("#controls")).to_contain_text("Dwarven spellcasting")
    card = page.locator(".spell-results article[data-available='true']").first
    card.locator("p").first.click()
    button("Learn selected spells").click()
    button("Finish character").click()
    heading("Character complete")
    expect(page.locator("#controls")).to_contain_text("Dwarven spellcasting")
    if screenshots:
        page.locator("#controls").get_by_text("Dwarven spellcasting.", exact=True).scroll_into_view_if_needed()
    capture("dwarf-spell-sheet")
    dwarf = round_trip("dwarf")
    assert "Sorcery" not in dwarf["skills"] and len(dwarf["known_spells"]) == 1

    page.locator("#import-character").set_input_files(saves["revenant_retired"])
    expect(page.locator("#summary")).to_contain_text("Revenant (pre-transformation)")
    expect(page.locator("#summary")).to_contain_text("Revenant abilities take effect after retirement spending.")
    expect(page.locator("#history")).to_contain_text("Injury reduced STR 10 → 9 · DEX 8 → 7 · END 6 → 5.")
    expect(page.locator("#history")).not_to_contain_text("Returned as a Revenant")
    page.locator('[data-benefit-mode="gold"]').click()
    button("Confirm: Roll gold").click()
    button("Acknowledge reward").click()
    button("Finish character").click()
    heading("Character complete")
    expect(page.locator("#summary")).not_to_contain_text("pre-transformation")
    expect(page.locator("#controls")).to_contain_text("Stamina 9 · Lifeblood 18")
    expect(page.locator("#controls")).to_contain_text("Transformation after mustering out · END 5 → 7 · SOC 5 → 3")
    expect(page.locator("#history").get_by_text(
        "Returned as a Revenant after mustering out · END 5 → 7 · SOC 5 → 3.", exact=True)).to_have_count(1)
    expect(page.locator("#controls")).to_contain_text("Revenant’s unfinished mission")
    capture("revenant-transformation")
    revenant = round_trip("revenant")
    assert revenant["species_transformed"] and revenant["characteristics"]["END"] == 7
    assert revenant["characteristics"]["SOC"] == 3 and revenant["skills"]["Athletics"] == 2
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    assert not errors, errors
    context.close()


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
        app.dependency_overrides[get_command_die] = lambda: lambda save, command: die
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
            screenshots = os.environ.get("SOC2_SCREENSHOTS")
            screenshots = Path(screenshots) if screenshots else None
            if screenshots:
                screenshots.mkdir(parents=True, exist_ok=True)
            edge_saves = edge_characters(base, faces, directory)
            for width, height in ((1280, 900), (390, 844)):
                faces[:] = [3, 4, 3, 4, 2, 2, 4, 4, 4, 4, 3, 3, 3, 3, 2, 1, 3, 3, 6, 6, 3, 2, 6, 6, 2, 1]
                exercise(browser, base, {"width": width, "height": height}, directory, edge_saves, screenshots)
                assert not faces
                print(f"{width}×{height}: Barbarian, Noble, Sorcerer and Shaman flows, details, JSON and saved-character management passed")
                faces[:] = [5, 6, 1, 5, 6, 1, 2, 1, 3, 3, 1, 6, 6, 2, 3, 1, 3, 4, 6, 6] + [3, 4] * 6
                exercise_settings(browser, base, {"width": width, "height": height}, screenshots, edge_saves["legacy_options"])
                assert not faces
                print(f"{width}×{height}: persistent settings, point editing, Service tables, switch cancellation and log chronology, packages and ranks passed")
                faces[:] = [6, 4, 3, 3, 1, 1, 1, 3, 3]
                exercise_species(browser, base, {"width": width, "height": height}, directory, edge_saves["halfling_aging"], screenshots)
                assert not faces
                print(f"{width}×{height}: species selection, Centaur lifepath, portable saves, and Halfling aging passed")
                faces[:] = [2, 1, 1]
                exercise_species_retirement(browser, base, {"width": width, "height": height}, directory, edge_saves, screenshots)
                assert not faces
                print(f"{width}×{height}: sole Dwarf career preview, Dwarf spell notice and selection, Revenant transformation and portable saves passed")
            browser.close()
        finally:
            server.should_exit = True
            thread.join(timeout=5)
            app.dependency_overrides.clear()


if __name__ == "__main__":
    main()
