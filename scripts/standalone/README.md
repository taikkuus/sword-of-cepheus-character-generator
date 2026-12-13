# Fantasy Lifepath

**Sword of Cepheus 2e Character Creator** is an unofficial tool for rolling and assigning characteristics, pursuing careers, resolving events, and preparing a character for play. Version `1.0.0-rc.2` runs the Python rules engine in the browser and stores the character library on the device. [User guide](docs/USER_GUIDE.md)

![Fantasy Lifepath character assignment](docs/screenshots/milestone-7.3/characteristics-1280.png)

## Run locally

With Python 3.12 or 3.14, from the project directory:

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements-fantasy-dev.txt
python scripts/build_fantasy.py
python -m http.server 2027 --bind 127.0.0.1 --directory dist/site
```

In PowerShell, use `.venv\Scripts\Activate.ps1` to activate the virtual environment. Open [Fantasy Lifepath](http://127.0.0.1:2027/fantasy-lifepath/). Keep the same address across upgrades or export JSON from **Manage characters** and import it at the new address. [Deployment and backups](docs/DEPLOYMENT.md) · [Development](docs/DEVELOPMENT.md)

## Rules and attribution

Fantasy Lifepath implements Sword of Cepheus 2e character generation and credits Stellagama Publishing, T.W. Wombat, and the applicable OGL and SRD sources. It builds on avorial’s original Traveller Character Creator.

[Stellagama Publishing](https://www.drivethrurpg.com/browse/pub/9571/Stellagama-Publishing) · [Original Traveller project](https://github.com/avorial/MG-traveller-character-generator) · [MIT software notice](LICENSE) · [Open Game License](licenses/OGL-1.0a.txt) · [Rules-content notices](licenses/RULES-CONTENT.md) · [Runtime notices](licenses/BROWSER-RUNTIME.md) · [Rules implementation](docs/RULES.md)
