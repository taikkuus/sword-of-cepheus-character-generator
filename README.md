# Fantasy Lifepath

> [!IMPORTANT]
> **Fantasy Lifepath development has moved.** Use the independent repository for current releases, documentation and issue reports. This fork preserves the original project history, documentation and attribution.
>
> [Open Fantasy Lifepath](https://taikkuus.github.io/fantasy-lifepath/) · [Visit the maintained repository](https://github.com/taikkuus/fantasy-lifepath)

**Sword of Cepheus 2e Character Creator** is an unofficial community tool for creating human and non-human characters. Choose a species and career, resolve each term, then keep the lifepath and character summary for your table. The `1.0.0-rc.2` candidate runs the existing Python rules engine inside the browser and saves characters locally.

![Fantasy Lifepath characteristics](docs/screenshots/milestone-7.3/characteristics-1280.png)

## Run locally

With Python 3.12 or 3.14, from a checkout:

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements-fantasy-dev.txt
python scripts/build_fantasy.py
python -m http.server 2027 --bind 127.0.0.1 --directory dist/site
```

In PowerShell, use `.venv\Scripts\Activate.ps1` to activate. Open [the character creator](http://127.0.0.1:2027/fantasy-lifepath/). The build downloads and verifies its runtime once. At run time the static host serves every necessary file. [Deployment and fallback](docs/DEPLOYMENT.md) · [Development and tests](docs/DEVELOPMENT.md)

## Characters and backups

The library is in IndexedDB. Use **Manage characters** to resume, rename, delete or export a character. Moving from `/soc2` at the same protocol, hostname and port reuses that library. If any part of that address changes, export JSON from the old site and import it on the new site. [User guide](docs/USER_GUIDE.md)

## Project and attribution

This repository is the historical fork. A fantasy-only source snapshot is prepared for the independent project at `taikkuus/fantasy-lifepath`. The historical fork continues to serve the inherited Traveller app and fantasy `/soc2` during the transition. [Source transition](docs/SOURCE_TRANSITION.md) · [Inherited Traveller documentation](docs/TRAVELLER.md)

Fantasy Lifepath builds on avorial’s Traveller Character Creator. Stellagama Publishing granted permission for this independent project to identify its compatibility with Sword of Cepheus 2e. The software, rules content and browser runtime carry separate notices. [Stellagama Publishing](https://www.drivethrurpg.com/browse/pub/9571/Stellagama-Publishing) · [Original project](https://github.com/avorial/MG-traveller-character-generator) · [MIT software notice](LICENSE) · [Rules-content and SRD notices](licenses/RULES-CONTENT.md) · [Open Game License 1.0a](licenses/OGL-1.0a.txt) · [Browser runtime notices](licenses/BROWSER-RUNTIME.md)

[Rules reference](docs/RULES.md) · [Changelog](CHANGELOG.md) · [Release candidate](docs/RELEASE_1_0_0_RC_2.md) · [Milestone report](docs/MILESTONE_7_3.md)
