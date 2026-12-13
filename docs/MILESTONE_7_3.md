# Milestone 7.3 · Standalone project and browser execution

Fantasy Lifepath `1.0.0-rc.2` runs the accepted Sword of Cepheus 2e character generator using Python in a browser worker. The self-hosted static build and prepared Pages workflow use the existing three-column UI, IndexedDB and JSON format. The original fork retains its history and combined app, including native fantasy at `/soc2`. [Architecture and performance](BROWSER_EXECUTION.md)

## Delivered

- Shared Python service for schema validation, deterministic journal replay, retry-safe action processing and presentation.
- Checked Pyodide and Python package distribution, module worker, build-time HTML, project-path navigation and local character processing.
- Full existing catalog and mechanics, including generation options, human and non-human careers, spells, referee entitlements, annotations and the historical profiles.
- Fantasy-only, independently testable source snapshot and initialization procedure, with upstream attribution and software, runtime and rules licenses.
- Static verification in CI and a manually authorized deployment workflow scoped to the independent repository.

Schema 1 Barbarian files migrate to schema 2 using existing migration rules. The existing site-storage keys carry forward libraries on an unchanged origin. Save schema, profile IDs and rules data are identical to the accepted baseline. [Migration instructions](USER_GUIDE.md#browser-storage-and-privacy) · [Source inventory](SOURCE_TRANSITION.md)

## Verification

- Accepted main and the integration branch each passed **1,790 pytest tests** and **514 Traveller smoke paths**.
- The independently generated snapshot built and passed all **764 fantasy tests** with pinned native dependencies.
- HTTP browser regressions passed at 1280 and 390 px, including life and career events, setting changes, species and spell restrictions, historical save import, quota errors, migration, competing tabs, JSON export, and privacy notices.
- The static artifact passed Chromium and Firefox ESR verification at desktop and 390 px widths under `/fantasy-lifepath/`. Chromium covered shared worker recovery, storage failures and competing tabs. Both browsers completed the four desktop parity lifepaths and exercised mobile-width setup. [Test coverage and measurements](BROWSER_EXECUTION.md)
- A same-origin upgrade from the accepted Milestone 7.2 HTTP app preserved IndexedDB, resumed the character and recorded and exported a new action. The supplied historical JSON validated, imported and resumed after migration from schema 1 to 2.
- The five WebAssembly Python distributions returned zero known PyPI vulnerabilities during audit. [CPython, compiled dependency and container review](SECURITY_REVIEW.md)

| Desktop | Mobile-width |
| --- | --- |
| ![Desktop characteristic assignment](screenshots/milestone-7.3/characteristics-1280.png) | ![Mobile-width characteristic assignment](screenshots/milestone-7.3/characteristics-390.png) |

## Manual acceptance

1. Build and serve the snapshot at `/fantasy-lifepath/`. Open the creator, Settings, About, Help and the licenses directly, then refresh those pages.
2. Complete a Human lifepath through retirement and finalization. Run a Centaur or Dwarf path and check the species-specific UI, optional settings and spell restrictions.
3. Import a historical export and an existing pending save. Resume both, continue the pending character and export it. Check referee annotations on a completed sheet.
4. Open two tabs at the same address, resume the same character and submit overlapping updates. Confirm only the first commit at that revision succeeds.
5. Export from another browser or origin and import into the candidate. Verify the new copy, persist a change, refresh and confirm it remains.
6. Verify layout and usability on a physical phone and review the release checklist before authorizing distribution.

## Public release decisions

The optional Linux AMD64 image built and passed its non-root, read-only smoke test. The Cloud build used its trusted CA as a temporary build secret for package downloads. Physical devices and Safari remain unverified.

The project owner still needs to authorize the new repository and public distribution, decide how to signpost the original fork, finish the third-party and compiled dependency review, and approve Pages deployment and release tagging. [Licensing review](LICENSING_REVIEW.md) · [Security review](SECURITY_REVIEW.md) · [Release procedure](RELEASING.md)
