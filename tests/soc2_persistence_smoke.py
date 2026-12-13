"""Exercise storage failure, server replacement, and local migration in Chromium."""
import json
import os
import socket
import subprocess
import sys
import tempfile
import time
from contextlib import contextmanager
from pathlib import Path
from uuid import uuid4

import httpx
from playwright.sync_api import expect, sync_playwright

from tests.soc2_browser_smoke import browser_document, start_lifepath


@contextmanager
def serve(module, port, environment):
    process = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", module, "--host", "127.0.0.1", "--port", str(port),
         "--no-access-log", "--log-level", "error"],
        env=environment,
    )
    try:
        for _ in range(100):
            assert process.poll() is None
            try:
                if httpx.get(f"http://127.0.0.1:{port}/soc2", timeout=0.5).is_success:
                    break
            except httpx.TransportError:
                pass
            time.sleep(0.05)
        else:
            raise AssertionError("Server did not become ready")
        yield
    finally:
        process.terminate()
        process.wait(timeout=10)


def button(page, label):
    return page.get_by_role("button", name=label, exact=True)


def heading(page, text):
    expect(page.locator("#phase-title")).to_have_text(text)


def create_character(page, name):
    page.get_by_label("Name", exact=True).fill(name)
    start_lifepath(page)
    expect(page.locator("#summary h3").first).to_have_text(name)


def migrate(page, origin, directory):
    response = page.request.post(f"{origin}/api/soc2/characters", data={"name": "Legacy Warden"})
    assert response.ok
    key = response.json()["id"]
    missing = str(uuid4())
    path = directory / "legacy" / f"{key}.json"
    original = path.read_bytes()
    page.evaluate("([id, missing]) => localStorage.setItem('soc2-v1-library', "
                  "JSON.stringify({[id]: 'Legacy Warden', [missing]: 'Lost Warden'}))", [key, missing])
    button(page, "Manage characters").click()
    button(page, "Migrate older saves").click()
    status = page.locator("#character-manager-status")
    expect(status).to_contain_text("Copied 1 character")
    expect(status).to_contain_text("Lost Warden · legacy save missing")
    assert browser_document(page, key) == json.loads(original)
    button(page, "Migrate older saves").click()
    expect(status).to_contain_text("1 character already migrated")
    expect(page.locator("#character-list li")).to_have_count(1)
    page.locator("#character-list").get_by_role("button", name="Delete permanently").click()
    page.locator("#confirm-deletion").get_by_role("button", name="Delete permanently").click()
    expect(status).to_contain_text("Permanently deleted 1 character")
    button(page, "Migrate older saves").click()
    expect(status).to_contain_text("1 character already migrated")
    assert browser_document(page, key) is None
    assert path.read_bytes() == original
    page.get_by_role("dialog", name="Manage characters").get_by_role("button", name="Close").click()


def exercise_failures(page, origin):
    previous = browser_document(page)
    key = previous["id"]
    action_path = "**/api/soc2/local/actions"
    confirm = button(page, "Confirm characteristics")
    lost = []

    def lose_response(route):
        response = route.fetch()
        assert response.ok
        lost.append(response.json()["save"])
        route.abort()

    page.route(action_path, lose_response, times=1)
    confirm.click()
    expect(page.locator("#notice")).to_contain_text("server could not be reached")
    assert browser_document(page, key) == previous

    page.route(action_path, lambda route: route.fulfill(json={"save": None}), times=1)
    confirm.click()
    expect(page.locator("#notice")).to_contain_text("incomplete character")
    assert browser_document(page, key) == previous

    page.evaluate("""() => {
        window.originalPut = IDBObjectStore.prototype.put;
        IDBObjectStore.prototype.put = function () { throw new DOMException("Full", "QuotaExceededError"); };
    }""")
    confirm.click()
    expect(page.locator("#notice")).to_contain_text("Browser storage is full. Progress was not saved.")
    assert browser_document(page, key) == previous
    page.evaluate("() => { IDBObjectStore.prototype.put = window.originalPut; }")
    confirm.click()
    heading(page, "Choose a background")
    assert browser_document(page, key) == lost[0]

    other = page.context.new_page()
    assert other.goto(origin).ok
    heading(other, "Choose a background")
    revision = browser_document(page)["revision"]
    commands = page.evaluate("""async ({key, revision}) => (await Promise.allSettled(
        ["North Warden", "South Warden"].map(value => applyBrowserCommand(key, {
            revision, action_id: actionId(), action: {kind: "rename", value},
        }))
    )).map(result => result.status)""", {"key": key, "revision": revision})
    assert sorted(commands) == ["fulfilled", "rejected"]
    expect(other.locator("#notice")).to_contain_text("changed in another tab")
    assert browser_document(other, key)["revision"] == revision + 1
    other.close()
    page.reload()
    heading(page, "Choose a background")
    page.context.set_offline(True)
    try:
        with page.expect_download() as download:
            button(page, "Export JSON").click()
        assert json.loads(download.value.path().read_text()) == browser_document(page, key)
    finally:
        page.context.set_offline(False)


def main():
    with tempfile.TemporaryDirectory() as temp, sync_playwright() as playwright:
        directory = Path(temp)
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        origin = f"http://127.0.0.1:{port}"
        environment = {
            **os.environ, "SOC2_SAVE_DIR": str(directory / "legacy"),
            "VISITORS_FILE": str(directory / "visitors.json"),
            "SOC2_DICE_KEY": "test-only-key-for-restart-verification",
        }
        chromium = os.environ.get("CHROMIUM_PATH")
        screenshots = os.environ.get("SOC2_SCREENSHOTS")
        for width, height in ((1280, 900), (390, 844)):
            profile = directory / f"browser-{width}"
            viewport = {"width": width, "height": height}
            with serve("tests.fantasy_dev:app", port, environment):
                context = playwright.chromium.launch_persistent_context(
                    profile, executable_path=chromium, viewport=viewport, accept_downloads=True,
                )
                page = context.pages[0]
                assert page.goto(f"{origin}/soc2").ok
                migrate(page, origin, directory)
                create_character(page, "Local Warden")
                original = browser_document(page)
                legacy_files = {p: p.read_bytes() for p in (directory / "legacy").glob("*")}
                context.close()
            with serve("app.fantasy:app", port, environment):
                context = playwright.chromium.launch_persistent_context(
                    profile, executable_path=chromium, viewport=viewport, accept_downloads=True,
                )
                page = context.pages[0]
                assert page.goto(origin).ok
                heading(page, "Assign characteristics")
                assert browser_document(page) == original
                exercise_failures(page, origin)
                button(page, "New character").click()
                create_character(page, "Second Warden")
                button(page, "Manage characters").click()
                expect(page.locator("#character-list li")).to_have_count(2)
                expect(button(page, "Migrate older saves")).to_have_count(0)
                expect(page.locator("#legacy-save-notice")).to_be_visible()
                if screenshots:
                    path = Path(screenshots) / f"browser-library-{width}.png"
                    path.parent.mkdir(parents=True, exist_ok=True)
                    page.screenshot(path=path, animations="disabled")
                context.close()

                browser = playwright.chromium.launch(executable_path=chromium)
                independent = browser.new_page(viewport=viewport)
                assert independent.goto(origin).ok
                heading(independent, "Character setup")
                expect(independent.locator("#saved-character option")).to_have_count(1)
                browser.close()
                assert {p: p.read_bytes() for p in legacy_files} == legacy_files
                assert set((directory / "legacy").glob("*")) == set(legacy_files)
            print(f"{width}×{height}: migration, browser and server restart, lost response, quota, competing tab, offline export and independent library passed")


if __name__ == "__main__":
    main()
