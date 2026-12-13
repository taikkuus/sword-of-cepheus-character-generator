"""Exercise the emitted Pages artifact with a static server and real browsers."""
import argparse
from contextlib import contextmanager
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
from statistics import median
from threading import Thread
from time import perf_counter
from uuid import uuid4

from playwright.sync_api import expect, sync_playwright

from app import soc2_service as service
from app.fantasy_meta import VERSION
from tests.soc2_browser_smoke import browser_document, start_lifepath
from tests.soc2_persistence_smoke import button, heading
from tests.soc2_worker_paths import exercise_paths

expect.set_options(timeout=20000)


class StaticHandler(SimpleHTTPRequestHandler):
    def log_message(self, _format, *_args):
        pass

    def end_headers(self):
        if "/runtime/" in self.path or "static/" in self.path:
            self.send_header("Cache-Control", "public, max-age=600")
        super().end_headers()


@contextmanager
def serve_static(directory):
    handler = partial(StaticHandler, directory=directory)
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}"
        finally:
            server.shutdown()
            thread.join()


def loaded(response):
    # Firefox exposes conditional navigation responses even when the cached page
    # loads successfully. The caller still verifies the displayed content.
    assert response and (response.ok or response.status == 304), (
        (response.status, response.url) if response else "No navigation response"
    )


def send(page, operation, body):
    value = page.evaluate(
        """async ([operation, serialized]) =>
          JSON.stringify(await fantasyRules.request(operation, JSON.parse(serialized)))""",
        [operation, json.dumps(body)],
    )
    return json.loads(value)


def verify_history(page):
    for profile in ("barbarian-1", "human-2", "human-3", "human-4", "human-5", "human-6"):
        previous = service.process("characters", {"name": "Prior release"}, version=profile)["save"]
        resumed = send(page, "resume", previous)["save"]
        assert previous == resumed
        imported = send(page, "import", previous)["save"]
        assert imported == {**previous, "id": imported["id"]}
    legacy = service.process("characters", {"name": "Original Barbarian"}, version="barbarian-1")["save"]
    legacy = {**legacy, "schema_version": 1, "origin_name": None}
    migrated = send(page, "import", legacy)["save"]
    assert migrated["schema_version"] == 2 and migrated["data_version"] == "barbarian-1"
    invalid = {**legacy, "ruleset": "traveller"}
    error = page.evaluate("save => fantasyRules.request('import', save).catch(error => error.status)", invalid)
    assert error == 422


def verify_failures(page, origin):
    context = page.context
    previous = browser_document(page)
    key = previous["id"]
    confirm = button(page, "Confirm characteristics")
    # Simulate the worker exiting before delivering a reply to the UI.
    page.evaluate("""() => {
      window.workerSend = Worker.prototype.postMessage;
      Worker.prototype.postMessage = function () {
        this.terminate();
        this.dispatchEvent(new Event('error'));
      };
    }""")
    confirm.click()
    expect(page.locator("#notice")).to_contain_text("saved progress was kept")
    assert browser_document(page, key) == previous
    page.evaluate("() => { Worker.prototype.postMessage = window.workerSend; }")
    page.evaluate("() => fantasyRules.connect()")

    page.evaluate("""() => {
      window.originalPut = IDBObjectStore.prototype.put;
      IDBObjectStore.prototype.put = function () { throw new DOMException("Full", "QuotaExceededError"); };
    }""")
    confirm.click()
    expect(page.locator("#notice")).to_contain_text("Browser storage is full")
    assert browser_document(page, key) == previous
    page.evaluate("() => { IDBObjectStore.prototype.put = window.originalPut; }")
    confirm.click()
    heading(page, "Choose a background")
    committed = browser_document(page, key)
    assert committed["revision"] == previous["revision"] + 1

    other = context.new_page()
    loaded(other.goto(origin))
    heading(other, "Choose a background")
    command = {"revision": committed["revision"], "action_id": str(uuid4()),
               "action": {"kind": "rename", "value": "Local Warden"}}
    before = {"save": committed, "command": command}
    assert send(page, "actions", before) == send(other, "actions", before)
    outcomes = page.evaluate("""async ({key, revision}) => (await Promise.allSettled(
      ["Warden A", "Warden B"].map(value => applyBrowserCommand(key, {
        revision, action_id: actionId(), action: {kind: "rename", value},
      }))
    )).map(result => result.status)""", {"key": key, "revision": committed["revision"]})
    assert sorted(outcomes) == ["fulfilled", "rejected"]
    expect(other.locator("#notice")).to_contain_text("changed in another tab")
    assert browser_document(other, key)["revision"] == committed["revision"] + 1
    other.close()
    page.reload()
    page.evaluate("() => fantasyRules.connect()")
    heading(page, "Choose a background")
    backup = browser_document(page, key)
    with page.expect_download() as download:
        button(page, "Export JSON").click()
    assert json.loads(download.value.path().read_text()) == backup
    page.locator("#import-character").set_input_files(
        {"name": "backup.json", "mimeType": "application/json", "buffer": json.dumps(backup).encode()}
    )
    page.wait_for_function("id => document.getElementById('saved-character').value !== id", arg=key)
    imported = browser_document(page)
    assert imported["id"] != key and imported == {**backup, "id": imported["id"]}


def exercise(browser, origin, viewport, screenshots):
    app = origin + "/fantasy-lifepath/"
    context = browser.new_context(viewport=viewport, accept_downloads=True)
    page = context.new_page()
    external = []
    errors = []
    requests = []
    context.on("request", lambda request: requests.append((request.method, request.url)))
    context.route("**/*", lambda route: route.continue_() if route.request.url.startswith(origin + "/")
                  else (external.append(route.request.url), route.abort()))
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("console", lambda message: errors.append(message.text)
            if "Content Security Policy" in message.text else None)

    start = perf_counter()
    loaded(page.goto(app))
    page.evaluate("() => fantasyRules.connect()")
    cold = (perf_counter() - start) * 1000
    expect(page).to_have_title("Fantasy Lifepath · Sword of Cepheus 2e Character Creator")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    if viewport["width"] > 800:
        metrics = exercise_paths(lambda operation, body: send(page, operation, body))
        verify_history(page)
        # A timer scheduled by the UI executes while a replay is queued in the worker.
        assert page.evaluate("""async () => {
          const save = (await fantasyRules.request('characters', {name: 'Timer'})).save;
          const work = fantasyRules.request('resume', save).then(() => 'worker');
          const timer = new Promise(resolve => queueMicrotask(() => resolve('ui')));
          return await Promise.race([work, timer]) === 'ui';
        }""")
    else:
        metrics = {}
    context.unroute_all()  # Playwright routing disables the browser HTTP cache.
    page.reload()
    page.evaluate("() => fantasyRules.connect()")
    start = perf_counter()
    page.reload()
    page.evaluate("() => fantasyRules.connect()")
    warm = (perf_counter() - start) * 1000

    if viewport["width"] > 800:
        # Block the runtime on a fresh page, then resume normally on retry.
        broken = context.new_page()
        broken.add_init_script("""(() => {
          const NativeWorker = globalThis.Worker;
          let first = true;
          globalThis.Worker = class extends NativeWorker {
            constructor(url, options) {
              super(first ? new URL('missing-worker.js', location.href) : url, options);
              first = false;
            }
          };
        })();""")
        loaded(broken.goto(app))
        expect(broken.locator("#notice")).to_contain_text("saved progress was kept")
        broken.evaluate("() => fantasyRules.connect()")
        broken.close()
    page.get_by_label("Name", exact=True).fill("<b>Forest Warden</b>")
    start_lifepath(page)
    heading(page, "Assign characteristics")
    expect(page.locator("#summary h3").first).to_have_text("<b>Forest Warden</b>")
    expect(page.locator("#summary h3 b")).to_have_count(0)
    if screenshots:
        screenshots.mkdir(parents=True, exist_ok=True)
        page.screenshot(path=screenshots / f"characteristics-{viewport['width']}.png", animations="disabled")
    verify_failures(page, app)
    for route, phrase in (("settings/", "Character Generation Settings"), ("about/", "unofficial"),
                          ("help/", "Character generation and validation run on this device."),
                          ("notices/ogl.txt", "Stellagama"), ("notices/runtime.txt", "Pyodide")):
        loaded(page.goto(app + route))
        expect(page.locator("body")).to_contain_text(phrase)
        loaded(page.reload())
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    assert not errors and not external, (errors, external)
    assert all(method == "GET" and url.startswith(origin + "/") and "/api/" not in url
               for method, url in requests), requests
    print(json.dumps({"browser": browser.browser_type.name, "version": browser.version, "width": viewport["width"],
                      "cold_ms": round(cold, 1), "cached_ms": round(warm, 1),
                      "operations_ms_median": {key: round(median(values), 1) for key, values in metrics.items()}}),
          flush=True)
    context.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--site", type=Path, required=True)
    parser.add_argument("--browser", choices=("chromium", "firefox", "both"), default="both")
    parser.add_argument("--screenshots", type=Path)
    args = parser.parse_args()
    with serve_static(args.site) as origin, sync_playwright() as playwright:
        for name in ("chromium", "firefox") if args.browser == "both" else (args.browser,):
            executable = os.environ.get("CHROMIUM_PATH") if name == "chromium" else None
            with getattr(playwright, name).launch(executable_path=executable) as browser:
                for width, height in ((1280, 900), (390, 844)):
                    exercise(browser, origin, {"width": width, "height": height},
                             args.screenshots if name == "chromium" else None)


if __name__ == "__main__":
    main()
