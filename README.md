# Fantasy Lifepath

Fantasy Lifepath is an unofficial character generator for players and referees running fantasy lifepath campaigns. Choose a species and a career, resolve the events of each term, then use the completed history at your table. The first standalone release candidate is being prepared for local acceptance.

| Character setup and assignment | Career training | Browser library |
|---|---|---|
| ![Centaur characteristics](docs/screenshots/milestone-4/centaur-assignment-1280.png) | ![Career training](docs/screenshots/milestone-4/athletics-training-1280.png) | ![Browser library](docs/screenshots/milestone-7.1/browser-library-1280.png) |

## Supported play

- **Human careers:** Barbarian, Commoner, Noble, Pirate, Priest, Rogue, Sailor, Scholar, Shaman, Soldier, Sorcerer, and Vagabond.
- **Non-human species:** Antediluvian, Centaur, Draconid, Dwarf, Elf, Geckofolk, Gnome, Goblin, Halfling, Insectoid, Revenant, and Troll.
- **Lifepath:** Training, career events, injuries, aging, retirement benefits, traits, spell entitlements, and referee annotations.
- **Options:** Fixed, rolled, or 42-point characteristics, chosen or rolled training, fixed or variable term length, skill ceilings, permitted human careers for non-humans, career switching, rank, and campaign packages.
- **Character library:** Resume, rename, delete, annotate, and move characters with portable JSON backups.

The completed summary supports character generation and reference during play. Dedicated playable sheets, printable PDFs, advanced export formats, Foundry VTT, and NPC or batch generation remain optional future work. The combined development app still contains the inherited Traveller tools. [Traveller documentation](docs/TRAVELLER.md)

## Run locally

### Standalone image from source

Requires Docker with the Compose plugin. From a checkout of this fork:

```sh
docker compose -f compose.fantasy.yml up -d --build
curl -fsS http://localhost:2027/healthz
```

Open [Fantasy Lifepath](http://localhost:2027/). Set `FANTASY_PORT` in the shell or a local `.env` file to change the port. After backing up characters, update the checkout and rebuild with the same command. Run `docker compose -f compose.fantasy.yml down` to stop and remove its containers.

### Standalone app without Docker

Use Python 3.12 and an isolated virtual environment:

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements-fantasy.txt
python -m uvicorn app.fantasy:app --host 127.0.0.1 --port 2027 --no-access-log
```

In PowerShell, activate with `.venv\Scripts\Activate.ps1`. The app serves `/`, `/soc2`, Help, About, and the generation settings page.

### Combined development stack

Run `docker compose up -d --build` from the checkout. Traveller is at [port 2026](http://localhost:2026/) and Fantasy Lifepath is at [the /soc2 path](http://localhost:2026/soc2). Set `HOST_PORT` to choose another port. Run `docker compose down` to stop and remove the development containers. [Development and test setup](docs/DEVELOPMENT.md)

### Install a published image

Once a release tag is available in GitHub Container Registry, download [compose.release.yml](compose.release.yml), choose its image version, and run `docker compose -f compose.release.yml up -d`. This configuration needs no source checkout or character volume. The candidate configuration is ready for release review. [Deployment, upgrade, rollback and health checks](docs/DEPLOYMENT.md)

## Character storage and backups

Complete characters stay in IndexedDB in the active browser profile. The standalone server receives character data for rules actions and validation and keeps no character save files. Clearing site data or changing the hostname, port, or protocol can separate you from a library. Export JSON from **Manage characters** before upgrading, moving addresses, or switching browsers. Older server saves can be copied using the combined app at their original origin. [User guide and migration](docs/USER_GUIDE.md)

## Rules and attribution

Fantasy Lifepath builds on avorial’s Traveller Character Creator. The software and third-party rules content have separate notices. Fantasy Lifepath is an independent project. [Original project](https://github.com/avorial/MG-traveller-character-generator) · [MIT](LICENSE) · [Rules-content notices](licenses/RULES-CONTENT.md) · [OGL 1.0a and Section 15](licenses/OGL-1.0a.txt)

[Rules reference and decisions](docs/RULES.md) · [Changelog](CHANGELOG.md) · [Release process](docs/RELEASING.md) · [Release candidate report](docs/MILESTONE_7_2.md)
