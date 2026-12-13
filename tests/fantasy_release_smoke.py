"""Verify branded standalone pages and the Milestone 7.1 browser store format."""
import json
import os
import socket
import tempfile
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

from app.fantasy_meta import VERSION
from tests.soc2_browser_smoke import browser_document
from tests.soc2_persistence_smoke import button, heading, serve


def exercise(browser, origin, viewport, screenshots):
    context = browser.new_context(viewport=viewport)
    page = context.new_page()
    external_requests = []
    policy_errors = []

    def route_request(route):
        if route.request.url.startswith(origin + "/"):
            route.continue_()
        else:
            external_requests.append(route.request.url)
            route.abort()

    context.route("http*://**/*", route_request)
    page.on("console", lambda message: policy_errors.append(message.text)
            if "Content Security Policy" in message.text else None)
    assert page.goto(origin + "/soc2/help").ok
    expect(page.get_by_role("heading", name="Fantasy Lifepath help")).to_be_visible()
    for phrase in ("IndexedDB", "JSON backups", "hostname, port, or protocol", "reverse proxies"):
        expect(page.locator("main")).to_contain_text(phrase)
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")

    # This raw row uses the store names, database version, metadata and pointer
    # from 7.1. The release does not write the fixture using its own JS helpers.
    response = page.request.post(origin + "/api/soc2/local/characters",
                                 data={"name": "<b>Warden</b>", "species": "human"})
    assert response.status == 201
    original = response.json()["save"]
    page.evaluate("""save => new Promise((resolve, reject) => {
      const request = indexedDB.open("soc2-character-saves", 1);
      request.onupgradeneeded = () => {
        request.result.createObjectStore("characters", {keyPath: "id"});
        request.result.createObjectStore("migrated");
      };
      request.onerror = () => reject(request.error);
      request.onsuccess = () => {
        const db = request.result;
        const tx = db.transaction("characters", "readwrite");
        tx.objectStore("characters").put({
          id: save.id, save,
          summary: {id: save.id, name: save.state.name, age: save.state.age, revision: 0,
                    career: null, species: null, status: "in_progress"},
        });
        tx.oncomplete = () => {
          db.close();
          localStorage.setItem("soc2-browser-active", save.id);
          resolve();
        };
        tx.onabort = () => reject(tx.error);
      };
    })""", original)

    assert page.goto(origin).ok
    heading(page, "Assign characteristics")
    expect(page).to_have_title("Fantasy Lifepath · Sword of Cepheus 2e Character Creator")
    expect(page.get_by_role("link", name=f"About v{VERSION}")).to_be_visible()
    expect(page.locator("#summary h3").first).to_have_text("<b>Warden</b>")
    expect(page.locator("#summary h3 b")).to_have_count(0)
    assert browser_document(page) == original

    button(page, "Change Species").click()
    detail = page.get_by_role("button", name="Details for Dwarf")
    detail.click()
    expect(page.locator("#mechanical-detail")).to_contain_text("Core rulebook")
    assert page.locator("#mechanical-detail").evaluate("el => el.getBoundingClientRect().bottom <= innerHeight")
    page.keyboard.press("Escape")
    button(page, "Cancel species change").click()
    button(page, "Confirm characteristics").click()
    heading(page, "Choose a background")
    with page.expect_download() as download:
        button(page, "Export JSON").click()
    assert download.value.suggested_filename == "b-Warden-b-fantasy-lifepath-character.json"
    saved = json.loads(download.value.path().read_text())
    assert saved["schema_version"] == original["schema_version"]
    assert saved["data_version"] == original["data_version"]
    assert len(saved["journal"]) == 1

    page.get_by_role("link", name=f"About v{VERSION}").click()
    expect(page.get_by_role("heading", name="About Fantasy Lifepath")).to_be_visible()
    expect(page.locator("main")).to_contain_text("unofficial")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    if screenshots:
        screenshots.mkdir(parents=True, exist_ok=True)
        page.screenshot(path=screenshots / f"about-{viewport['width']}.png", animations="disabled")
    page.get_by_role("link", name="Open Game License 1.0a and Section 15").click()
    expect(page.locator("body")).to_contain_text("Stellagama")
    page.goto(origin + "/soc2/help")
    if screenshots:
        page.screenshot(path=screenshots / f"help-{viewport['width']}.png", animations="disabled")
    missing = page.goto(origin + "/not-a-page")
    assert missing.status == 404
    expect(page).to_have_title("Page not found · Fantasy Lifepath")
    assert not external_requests, external_requests
    assert not policy_errors, policy_errors
    context.close()


def main():
    with tempfile.TemporaryDirectory() as tmp, sync_playwright() as playwright:
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        origin = f"http://127.0.0.1:{port}"
        screenshots = os.environ.get("SOC2_SCREENSHOTS")
        with serve("app.fantasy:app", port, {**os.environ, "SOC2_SAVE_DIR": tmp}):
            browser = playwright.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH"))
            for width, height in ((1280, 900), (390, 844)):
                exercise(browser, origin, {"width": width, "height": height},
                         Path(screenshots) if screenshots else None)
                print(f"{width}×{height}: release identity, 7.1 IndexedDB, help, notices, CSP and local requests passed")
            browser.close()


if __name__ == "__main__":
    main()
