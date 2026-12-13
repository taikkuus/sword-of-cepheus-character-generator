"""Copy the reviewed fantasy allowlist into a new directory and optional ZIP."""
import argparse
from pathlib import Path
import shutil
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from build_fantasy import ASSET_FILES, ENGINE_FILES, ROOT, paths

FILES = (
    *ASSET_FILES, *ENGINE_FILES,
    ".gitignore", ".github/ISSUE_TEMPLATE/*.yml", ".github/workflows/static-fantasy.yml",
    "LICENSE", "licenses/OGL-1.0a.txt", "licenses/RULES-CONTENT.md", "licenses/BROWSER-RUNTIME.md",
    "licenses/pyodide-runtime.json", "licenses/browser/*.txt",
    "Dockerfile.fantasy", "Dockerfile.fantasy.dockerignore", "compose.fantasy.yml",
    "requirements-fantasy.txt", "requirements-fantasy-dev.txt", "pytest.ini",
    "app/fantasy.py", "app/fantasy_meta.py", "app/soc2.py", "app/soc2_browser.py", "app/soc2_pages.py",
    "app/templates/soc2*.html",
    "tests/__init__.py", "tests/fantasy_dev.py", "tests/test_soc2*.py", "tests/soc2_*.py",
    "tests/fantasy_release_smoke.py",
    "scripts/build_fantasy.py", "CHANGELOG.md",
    "docs/USER_GUIDE.md", "docs/DEVELOPMENT.md", "docs/DEPLOYMENT.md", "docs/SECURITY_REVIEW.md",
    "docs/LICENSING_REVIEW.md", "docs/MILESTONE_7_3.md", "docs/RELEASING.md",
    "docs/RULES.md", "docs/RULE_DECISIONS.md",
    "docs/MILESTONE_1.md", "docs/MILESTONE_2.md", "docs/MILESTONE_2_1.md",
    "docs/MILESTONE_2_VERIFICATION.md", "docs/MILESTONE_3.md",
    "docs/MILESTONE_4.md", "docs/MILESTONE_7_1.md", "docs/MILESTONE_7_2.md",
    "docs/screenshots/milestone-3/*.png", "docs/screenshots/milestone-4/*.png",
    "docs/screenshots/milestone-7.1/*.png", "docs/screenshots/milestone-7.2/*.png",
    "docs/RELEASE_1_0_0_RC_2.md", "docs/BROWSER_EXECUTION.md", "docs/SOURCE_TRANSITION.md",
    "docs/screenshots/milestone-7.3/*.png",
)
OLD_REPOSITORY = "github.com/taikkuus/sword-of-cepheus-character-generator"
NEW_REPOSITORY = "github.com/taikkuus/fantasy-lifepath"


def snapshot(destination, bundle=None):
    destination.mkdir(parents=True, exist_ok=False)
    for source in paths(FILES):
        relative = source.relative_to(ROOT)
        target = destination / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        if relative.as_posix() in {"Dockerfile.fantasy", "app/soc2_pages.py"}:
            target.write_text(source.read_text(encoding="utf-8").replace(OLD_REPOSITORY, NEW_REPOSITORY),
                              encoding="utf-8")
        elif relative.as_posix() == "docs/MILESTONE_7_2.md":
            target.write_text(source.read_text(encoding="utf-8").replace(
                "(TRAVELLER.md)", f"(https://{OLD_REPOSITORY}/blob/2c2eea0/docs/TRAVELLER.md)"
            ), encoding="utf-8")
        else:
            shutil.copyfile(source, target)
    shutil.copyfile(ROOT / "scripts/standalone/README.md", destination / "README.md")
    if bundle:
        with ZipFile(bundle, "x", compression=ZIP_DEFLATED) as archive:
            for source in sorted(destination.rglob("*")):
                if source.is_file():
                    filename = (Path("fantasy-lifepath") / source.relative_to(destination)).as_posix()
                    archive.writestr(ZipInfo(filename), source.read_bytes(), compress_type=ZIP_DEFLATED)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--zip", type=Path)
    options = parser.parse_args()
    snapshot(options.destination, options.zip)
