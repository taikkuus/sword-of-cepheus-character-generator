# Fantasy Lifepath security review

## Static release

| Area | Implementation and limits |
| --- | --- |
| Data flow | Pages serves files over HTTPS. Journal replay, validation, dice, presentation and character storage stay in the browser. Ordinary hosting logs can contain asset requests. No character file, journal, or request body is uploaded by the app. |
| Runtime integrity | The build fetches pinned Pyodide and wheels over HTTPS and verifies each SHA-256, including the package lock. The runtime, modules and archive come from the application origin. The browser does not fetch executable updates from a CDN. Regenerate the artifact from an audited checkout and manifest. |
| Input and memory limits | JSON import and worker requests are byte-limited. Save parsing enforces the version and 512-entry action limit. Replay verifies receipts and reconstructed state. A worker timeout discards the operation and a later operation can start a new worker. Large local input can still consume browser resources. |
| Persistence and retry | Browser Web Crypto produces command IDs. A local dice stream derives from save ID, revision and command ID. The journal stores dice receipts for deterministic replay. The IndexedDB transaction compares the last revision and receipt before writing; worker failure and storage failure leave the previous valid row. This is a single-player tool. |
| Injection | The interface writes character-controlled strings as text, escapes template values, and serializes the catalog as JSON. Static pages use a same-origin meta CSP with WebAssembly compilation enabled, and a no-referrer policy. Modules and assets resolve locally under the repository path. There are no third-party JavaScript libraries other than the pinned runtime loader. |
| Host constraints | GitHub Pages does not supply project-defined response headers. The document CSP uses supported meta directives and does not depend on cross-origin isolation or SharedArrayBuffer. Independently served worker code and static resources do not inherit all document directives. Worker isolation keeps computation off the UI thread. It is not a security boundary against code with the same browser origin. |
| GitHub supply chain | CI pins third-party actions to commit SHAs and checks out with credentials disabled. PRs get read-only access. Pages write and OIDC permissions are scoped to the manually dispatched deployment job in the independent repository. Build from reviewed source and keep the prior artifact for rollback. |
| Private inputs | Runtime and page builders copy allowlisted paths rather than the checkout. Verify the archive contents and release diff. Keep personal JSON, PDFs, source extracts and publisher correspondence outside source and artifacts. |

## Dependency assessment

The five pinned Python wheel distributions returned **no known vulnerabilities** in the PyPI advisory audit on December 13, 2026. This audit covers the published Python package versions. It does not analyze Pyodide, CPython, bundled Rust or native libraries, the browser, or the tools used at build time.

Pyodide **314.0.8** ships a **CPython 3.14.2** base. Later CPython security releases address categories such as Expat XML parser defects (for example CVE-2026-4224), TLS validation, and tar extraction rules. The application does not pass character files to those components. The worker extracts only its checked build archive and uses JSON/Pydantic for player data. The browser path does not use native sockets, HTTP request parsing, archive import from users, or system-wide process/network services. It does parse untrusted local JSON and executes the pinned interpreter and wheel runtime, so review later CPython and upstream Pyodide fixes against the compiled modules before enabling public Pages. Use the upstream package source and license inventory for the compiled dependency assessment. [Pyodide releases](https://github.com/pyodide/pyodide/releases/tag/314.0.8) · [CPython source and release news](https://github.com/python/cpython/tree/3.14/Misc/NEWS.d)

To repeat the wheel check, list the exact package versions in a temporary requirements file and use `pip-audit --no-deps --disable-pip -r runtime-scan.txt`. A fresh result can change as advisories are published. The earlier Debian advisories apply to the optional Docker image and are outside the static distribution. [Dedicated runtime notices](../licenses/BROWSER-RUNTIME.md)

## Docker fallback

For local self-hosting, use the existing unprivileged, read-only image and hardened Compose configuration, HTTPS termination, and proxy body, rate and timeout limits. Keep the old combined legacy migration endpoints private. Review the image findings and proxy controls before any public container service. [Fallback operations](DEPLOYMENT.md#optional-docker-fallback)

A December 13 Trivy scan of the Linux AMD64 fallback found no Python vulnerabilities. An intermediate build flagged the GNU C Library advisory CVE-2026-136270, fixed in Debian’s `2.41-12+deb13u6`. The candidate installs that version for `libc6` and `libc-bin`. The updated image passes the read-only, no-network smoke test under UID 10001.

The patched image scan has 47 high findings across 11 distinct Debian advisories, with no fixed versions listed for those entries. The scan reports no critical or Python findings. The remaining high findings cover util-linux, ACL, ncurses, SQLite, systemd/udev and Perl. Keep the container behind the configured private ingress and review the remaining exposure before authorizing any public container service. These packages are outside the static release. [Milestone 7.2 scan baseline](MILESTONE_7_2.md)
