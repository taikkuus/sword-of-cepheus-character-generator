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
    page.get_by_label("STR", exact=True).select_option("10")
    expect(page.get_by_label("SOC", exact=True)).to_have_value("5")
    page.get_by_label("STR", exact=True).select_option("5")
    expect(page.get_by_label("SOC", exact=True)).to_have_value("10")
    for action in ("Assign scores", "Confirm background", "Enter career", "Train Service skill",
                   "Improve skill", "Improve skill", "Roll career event"):
        page.get_by_role("button", name=action, exact=True).click()
    expect(page.get_by_role("heading", name="Resolve a choice")).to_be_visible()
    expect(page.locator("#last-roll")).to_contain_text("3 + 4 = 7")
    page.reload()
    expect(page.get_by_role("heading", name="Resolve a choice")).to_be_visible()
    page.get_by_label("Outcome").select_option("Village")
    page.get_by_role("button", name="Confirm choice").click()
    expect(page.locator("#summary")).to_contain_text("Age 18")
    page.get_by_role("button", name="Retire", exact=True).click()
    page.get_by_role("button", name="Buy Barbarian equipment package").click()
    page.get_by_role("button", name="Roll gold", exact=True).click()
    expect(page.get_by_role("heading", name="Finalize your character")).to_be_visible(timeout=5000)
    page.get_by_label("Select trait", exact=True).select_option("Beast Friendship", timeout=5000)
    page.get_by_role("button", name="Select trait", exact=True).click()
    page.get_by_role("button", name="Finish character").click()
    expect(page.get_by_role("heading", name="Character complete")).to_be_visible()
    expect(page.locator("#summary")).to_contain_text("25 GP")
    expect(page.locator("#summary")).to_contain_text("Beast Friendship")
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
    with page.expect_download() as download:
        page.get_by_role("button", name="Export JSON").click()
    path = directory / "asa.json"
    download.value.save_as(path)
    exported = json.loads(path.read_text())
    assert exported["state"]["phase"] == "done"
    assert exported["state"]["terms"][0]["end_age"] == 18

    page.get_by_role("button", name="New character").click()
    expect(page.get_by_role("heading", name="Create a character")).to_be_visible()
    page.get_by_label("Resume", exact=True).select_option(exported["id"])
    expect(page.get_by_role("heading", name="Character complete")).to_be_visible()
    page.get_by_label("Import JSON").set_input_files(path)
    expect(page.locator("#saved-character option")).to_have_count(3)
    assert page.locator("#saved-character").input_value() != exported["id"]
    expect(page.get_by_role("heading", name="Character complete")).to_be_visible()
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
                faces[:] = [3, 4, 3, 4, 2]  # Career 7, Village 7, 20 GP.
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
