# Fantasy Lifepath source transition

## Provenance

Fantasy Lifepath started as a fantasy character generator in the fork `taikkuus/sword-of-cepheus-character-generator`. The accepted base for this extraction is Milestone 7.2 at `2c2eea0ad7cd1e612b2f53b5a043fe636b91460d`. Milestone 7.3 adds the transport split, Pages build and snapshot. The old repository retains the full upstream ancestry and original MIT licensing. The snapshot preserves the notice and credits avorial’s original project. [Accepted commit](https://github.com/taikkuus/sword-of-cepheus-character-generator/commit/2c2eea0ad7cd1e612b2f53b5a043fe636b91460d) · [Original project](https://github.com/avorial/MG-traveller-character-generator)

| Retained | Purpose |
| --- | --- |
| `app/engine/soc2*.py` and `app/data/soc2/*.json` | All accepted fantasy rules, tables, presentations and historical profiles. |
| `app/soc2_service.py`, `app/soc2_worker.py`, `app/static/js/soc2*.js` and `app/templates/soc2*.html` | Native and browser rules bridge, UI, browser storage, and static page generation. |
| `app/static/css/style.css` and `soc2.css` | Shared interface styles with retained MIT attribution. |
| `app/fantasy.py`, `soc2_browser.py`, `soc2_pages.py`, Docker and Compose | Optional stateless HTTP fallback and local self-hosting. |
| `app/soc2.py` and `tests/fantasy_dev.py` | Local filesystem-save migration and fixtures for historical tests. |
| Fantasy tests, rule decisions, screenshots, release docs, notices and Actions | Independent builds, regression coverage, review and release preparation. |

Excluded families include the combined app and Traveller entry point, Traveller engine and data, robots, NPC generation, templates, PDF/Foundry export, AI integrations, associated examples and tests, the inherited `VERSION`, and old container publishing workflows. Private rulebooks, extracts, user saves, logs, credentials, correspondence and Git history are outside the allowlist.

## Initialize the reviewed independent project

From the reviewed integration commit in the original fork, install the [fantasy development requirements](DEVELOPMENT.md) and run:

```sh
python scripts/make_fantasy_snapshot.py ../fantasy-lifepath --zip ../fantasy-lifepath-1.0.0-rc.2.zip
```

The destination is a new directory. The ZIP has deterministic order, content and timestamps. Build the extracted tree, run the fantasy tests and inspect the file list before initializing Git. Suggested description **Unofficial Sword of Cepheus 2e character creator with browser-local saves**.

```sh
cd ../fantasy-lifepath
git init -b main
git add .
git commit -m "Initialize Fantasy Lifepath 1.0.0-rc.2"
```

Once the owner approves, create a new empty GitHub repository at `taikkuus/fantasy-lifepath`, add it as `origin` and push the reviewed initial commit. Configure the release environment and Pages once authorized. Retain the original fork for history, add a project-moved notice when the new public site is available, and consider archiving the fork after a separate distribution and visibility review. [Release approval checklist](RELEASING.md)
