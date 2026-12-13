# Milestone 7.2 · Release preparation

## Candidate

Fantasy Lifepath `1.0.0-rc.1` is prepared for local acceptance. The public release proceeds through the remaining Milestone 7.3 gates below. The working application, standalone image metadata and downloadable character filenames use **Fantasy Lifepath**. The app version is independent of the Traveller version, save schema and game rules profiles.

- The app header links to responsive About and Help pages. They show the app version, upstream attribution, downloadable license text, storage behavior and help with character management and referee notes.
- The main README covers the standalone and combined modes. The original upstream-facing README text is preserved separately. [Traveller documentation](TRAVELLER.md)
- The standalone build pins its base digest and runtime packages, includes the software and rules notices, and source-allowlists its Docker context. The release Compose file pulls a selected GHCR version and retains non-root, read-only operation with a health check and no save volume.
- CI is configured to run the full regression suite and the standalone image smoke check. A separate registry workflow requires manual confirmation on `main` and an approved tag that matches the application version. RC tags do not change `latest`. [Release procedure](RELEASING.md)
- The licensing review records publisher and inherited-source decisions. The security review records scan results, build fixes and public proxy settings. [Licensing](LICENSING_REVIEW.md) · [Security](SECURITY_REVIEW.md)

## Verified

| Check | Result |
|---|---|
| `.venv/bin/python -m pytest -q` | 1,789 passed on the accepted baseline. The candidate passed 1,790, with two inherited development dependency warnings. |
| `.venv/bin/python tests/smoke_all_careers.py` | All 514 Traveller paths passed. |
| `python -m tests.soc2_browser_smoke`, `python -m tests.soc2_persistence_smoke` and `python -m tests.fantasy_release_smoke` | Each passed Chromium at 1280×900 and 390×844. Coverage includes lifepaths, portability and tab conflicts, existing storage keys, the version and brand, legal notices, Help, favicon, browser security policy and the absence of external requests. |
| Historical JSON | Four prior exports imported and resumed under their recorded profiles. They retained 80 journal receipts, original settings and the lifepath log after normalizing schema defaults. |
| Docker and Compose | The combined build served Traveller and fantasy routes. The standalone ran non-root without network, writable root or mounted volume. The old 7.1 image was replaced by the candidate using release Compose with a local image override. Chromium retained the same save and pending step. All three Compose files validated. The Cloud proxy CA was mounted temporarily for package retrieval. |
| CI and publishing configuration | Both workflows passed actionlint. Local checks confirmed RC tags leave `latest` alone, stable tags include it, and malformed versions are rejected. GitHub-hosted check status is visible on the PR. Registry publishing was left for the authorized release. |
| Architecture | The pinned Python base has an ARM64 manifest. A local ARM64 execution test failed with an exec-format error. The workflow targets the verified Linux AMD64 architecture. Native ARM64 build and smoke coverage remain future work. |
| Scans | Final pip-audit reported zero known vulnerabilities in installed Python packages. Trivy reported zero Python findings or critical findings and 47 high Debian package findings without an available fixed version in the scanned feed. [Scan inventory and dispositions](SECURITY_REVIEW.md#dependency-and-image-scan) |

## Short local acceptance

1. Run `docker compose -f compose.fantasy.yml up -d --build` and open [the local app](http://localhost:2027/). Check `/healthz` and the About version, and open Help and the three licensing notices on a desktop and phone-width browser.
2. At the same origin, resume a 7.1 character or import an exported file. Advance a pending choice, export with the new filename, and import once to confirm the journal and rules profile.
3. Compare `/api/soc2/characters` and other inherited paths against the standalone route list. Review the release Compose file, including the local binding, health check, dice key and volume-free operation.

## Milestone 7.3 release gates

1. Record publisher and project-owner clearance for the intended naming, rule labels and text, and public artifact scope. Resolve the inherited Traveller source-archive questions before distributing archives that include it. [Licensing review](LICENSING_REVIEW.md)
2. Refresh the scans and document disposition of the unresolved Debian advisories. Configure and exercise HTTPS, proxy rate and request limits, timeout and logging policies. [Security review](SECURITY_REVIEW.md) · [Deployment guide](DEPLOYMENT.md)
3. Confirm GitHub checks and manual acceptance on the intended commit. Obtain release authorization and protect the registry workflow environment. Publish the approved standalone image with an RC tag and record its digest.
4. Deploy the approved digest, smoke test the public origin and rollback, and finalize the stable tag and release notes after sign-off. [Release checklist](RELEASING.md)

## Screenshots

[About at desktop width](screenshots/milestone-7.2/about-1280.png) · [Help and privacy on mobile](screenshots/milestone-7.2/help-390.png)
