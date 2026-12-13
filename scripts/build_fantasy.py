"""Generate a self-hostable Fantasy Lifepath site at the configured URL path."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import re
import shutil
import tempfile
import sys
from urllib.request import urlopen
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from jinja2 import Environment, FileSystemLoader, select_autoescape

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.engine.soc2_presentation import catalog
from app.fantasy_meta import VERSION

ENGINE_FILES = (
    "app/engine/soc2.py", "app/engine/soc2_mishaps.py",
    "app/engine/soc2_presentation.py", "app/engine/soc2_reference.py",
    "app/soc2_service.py", "app/soc2_worker.py",
    *("app/data/soc2/" + name + ".json" for name in (
        "barbarian", "generation-options", "human-3-corrections", "human-careers",
        "human-shared", "magical-careers", "reward-reference", "skill-reference",
        "species-careers", "species-mishaps", "species", "spell-reference", "traits",
    )),
)
ASSET_FILES = (
    "app/static/css/style.css", "app/static/css/soc2.css", "app/static/fantasy-lifepath.png",
    *("app/static/js/" + name + ".js" for name in (
        "soc2", "soc2-details", "soc2-library", "soc2-settings",
        "soc2-storage", "soc2-worker", "soc2-worker-client",
    )),
)
TEMPLATES = {
    "index.html": "soc2.html",
    "settings/index.html": "soc2-settings.html",
    "about/index.html": "soc2-about.html",
    "help/index.html": "soc2-help.html",
    "404.html": "soc2-not-found.html",
}
NOTICES = {
    "software": "LICENSE", "ogl": "licenses/OGL-1.0a.txt",
    "rules": "licenses/RULES-CONTENT.md",
    "runtime": "licenses/BROWSER-RUNTIME.md",
}


def paths(patterns):
    return sorted({path for pattern in patterns for path in ROOT.glob(pattern) if path.is_file()})


def write_engine(destination):
    with ZipFile(destination, "w", compression=ZIP_DEFLATED) as archive:
        for path in sorted(ROOT / name for name in ENGINE_FILES):
            entry = ZipInfo(path.relative_to(ROOT).as_posix())
            archive.writestr(entry, path.read_bytes(), compress_type=ZIP_DEFLATED)


def stage_runtime(cache, destination):
    lock = json.loads((ROOT / "licenses/pyodide-runtime.json").read_bytes())
    cache.mkdir(parents=True, exist_ok=True)

    def stage(entry):
        name, expected = entry
        file = cache / name
        content = file.read_bytes() if file.is_file() else b""
        if hashlib.sha256(content).hexdigest() != expected["sha256"]:
            with urlopen(lock["source"] + name, timeout=60) as response:
                content = response.read(expected["bytes"] + 1)
            if len(content) != expected["bytes"] or hashlib.sha256(content).hexdigest() != expected["sha256"]:
                raise ValueError(f"Integrity check failed for {name}")
            file.write_bytes(content)
        (destination / name).write_bytes(content)

    with ThreadPoolExecutor(max_workers=5) as executor:
        list(executor.map(stage, lock["files"].items()))


def build(output, base, cache):
    if not re.fullmatch(r"/(?:[A-Za-z0-9_-]+/)*", base):
        raise ValueError("Base must be / or a path such as /fantasy-lifepath/.")
    site = output / base.strip("/")
    site.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as directory:
        engine = Path(directory) / "engine.zip"
        write_engine(engine)
        asset_hash = hashlib.sha256(engine.read_bytes())
        asset_hash.update((ROOT / "licenses/pyodide-runtime.json").read_bytes())
        for path in sorted(ROOT / name for name in ASSET_FILES):
            target = site / path.relative_to(ROOT / "app")
            target.parent.mkdir(parents=True, exist_ok=True)
            content = path.read_bytes()
            asset_hash.update(content)
            target.write_bytes(content)
        stamp = asset_hash.hexdigest()[:12]
        runtime = site / "runtime" / stamp
        runtime.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(engine, runtime / "engine.zip")
        stage_runtime(cache, runtime)
    templates = Environment(
        loader=FileSystemLoader(ROOT / "app/templates"),
        autoescape=select_autoescape(["html"]),
    )

    def route(path=""):
        if path.startswith("notices/"):
            return f"{base}{path}.txt"
        return f"{base}{path}/" if path else base

    templates.globals.update(
        fantasy_version=VERSION, project_url="https://github.com/taikkuus/fantasy-lifepath", route=route, browser_rules=True,
        asset=lambda path: f"{base}static/{path.split('?')[0]}?v={stamp}",
    )
    for target, template in TEMPLATES.items():
        destination = site / target
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(templates.get_template(template).render(
            catalog=catalog() if target == "index.html" else None, legacy_saves=False,
        ), encoding="utf-8")
    for name, source in NOTICES.items():
        target = site / "notices" / f"{name}.txt"
        target.parent.mkdir(exist_ok=True)
        shutil.copyfile(ROOT / source, target)
    for source in paths(("licenses/browser/*",)):
        directory = site / "notices" / "browser"
        directory.mkdir(exist_ok=True)
        shutil.copyfile(source, directory / source.name)
    (site / ".nojekyll").touch()
    if base != "/":
        shutil.copyfile(site / "404.html", output / "404.html")
    return site


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "dist/site")
    parser.add_argument("--base", default="/fantasy-lifepath/")
    parser.add_argument("--cache", type=Path, default=ROOT / ".cache/pyodide")
    options = parser.parse_args()
    print(build(options.output, options.base, options.cache))
