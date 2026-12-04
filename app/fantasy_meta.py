"""Release identity shared by native and container builds."""
from pathlib import Path
import re

EMBEDDED = Path(__file__).with_name("FANTASY_VERSION")
if EMBEDDED.is_file():
    VERSION = EMBEDDED.read_text(encoding="ascii").strip()
else:
    dockerfile = EMBEDDED.parents[1] / "Dockerfile.fantasy"
    VERSION = re.search(r"^ARG FANTASY_VERSION=(\S+)$", dockerfile.read_text(encoding="utf-8"), re.MULTILINE)[1]
