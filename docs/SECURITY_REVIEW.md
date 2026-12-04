# Standalone security review

## Application and operating limits

| Risk | Candidate behavior and operator action |
|---|---|
| Oversized or malformed input | The API requires JSON and rejects declarations over 1 MiB early. The streaming byte counter remains authoritative. The action journal is limited to 512 receipts and checked against saved state with deterministic replay. Malformed and inconsistent requests receive invalid-request responses. Size and replay limits reduce work per request, while an edge limit should still control sustained traffic and slow clients. |
| Concurrent and repeated requests | The container limits Uvicorn concurrency. Browser IndexedDB commits compare the previous revision and journal identity atomically. Repeating the same command uses the same server key and dice until restart or key change. Production Compose bounds CPU, memory and process count. |
| Browser injection and origin handling | Character text is assigned to text nodes in the fantasy JS. Jinja escapes rendered content and serializes the static catalog as JSON. The standalone app sends a same-origin CSP with framing and plugins disabled, MIME-sniff protection and a no-referrer policy. Chromium verifies that markup-like names display as text and that the app performs no cross-origin requests. Character APIs accept JSON and do not enable CORS. |
| Character and private data exposure | Standalone character responses and API errors are covered by `no-store`. Access logs are disabled in the image command. The frontend explains that the server receives character information for actions. Proxy settings remain under the host’s control. The image and static route allowlists exclude legacy stores, development data, API docs and inherited rules assets. |
| Runtime and build inputs | The Debian/Python base uses a manifest digest. The Python package list is pinned, including transitives, and installation checks dependency consistency. The release image runs as UID 10001. The release Compose file enforces a read-only root, dropped capabilities, no volumes and no-new-privileges. Exact version pins are used. A fully hashed lock and independently reproducible image digests are possible follow-up improvements. |
| HTTPS and traffic | Terminate TLS at a trusted reverse proxy, keep browser origins stable and trust forwarded headers only from that proxy. Enforce body, rate and timeout bounds. Avoid request-body logging and limit log retention. Set the dice key consistently across replicas. [Deployment configuration](DEPLOYMENT.md#https-and-proxy) |

Public readiness depends on reviewing a fresh image scan and operating the hardened Compose configuration behind HTTPS. Never expose the combined development app as the public Fantasy Lifepath service.

## Dependency and image scan

Scanned on December 4, 2026 with pip-audit on the actual installed Python distribution list and Trivy 0.77.0 on the local Linux AMD64 image. The Trivy database was updated December 4 and fetched from the official GHCR mirror. Scans used the full severity set without ignore rules.

| Scope | Milestone 7.1 baseline | Patched release candidate |
|---|---|---|
| pip-audit with the installed package set | 12 advisory rows for pip 25.0.1, including upstream aliases and repeated rows for the same advisory | No known vulnerabilities in the installed Python runtime packages |
| Trivy Python findings | 5 medium and 1 low | Zero |
| Trivy Debian findings | 54 high, 80 medium, 89 low, 12 unknown, zero critical | 47 high, 62 medium, 72 low, 12 unknown, zero critical |

The build uses pip 26.3 and removes pip and its bundled installer from the runtime. An intermediate scan had flagged vendored setuptools, including CVE-2025-47273. The final runtime has neither that bundled copy nor any pip-audit finding. The release build applies available Debian fixes for OpenSSL 3.5.10, Zstandard and the applicable login packages. The two OpenSSL high-severity advisory IDs and the Zstandard high-severity advisory are absent from the final scan.

The 47 remaining high entries represent these 11 distinct Debian advisories. Debian’s scanner feed listed no fixed version for the installed distribution. The Perl finding was marked fix deferred.

| Package family | High-severity advisories |
|---|---|
| util-linux and related libraries | CVE-2026-76642, CVE-2026-78408, CVE-2026-78409, CVE-2026-78410 |
| ACL | CVE-2026-54369 |
| ncurses | CVE-2025-69720 |
| SQLite | CVE-2026-119373, CVE-2026-119374, CVE-2026-119379 |
| systemd and udev libraries | CVE-2026-16742 |
| Perl base | CVE-2026-9538 |

The app does not invoke mount or login tools, systemd, Perl, or SQLite for its request handling. This limits expected exposure in the current read-only, capability-dropped container, but the findings remain open. The public release gate requires a fresh image scan and documented disposition for the unresolved high findings. The Debian security rows are available from a local re-scan. Python advisories alone do not cover those packages.

```sh
trivy image --db-repository ghcr.io/aquasecurity/trivy-db:2 --scanners vuln fantasy-lifepath:local
docker run --rm --network none --entrypoint python fantasy-lifepath:local -c 'from importlib.metadata import distributions; print("\n".join("{}=={}".format(d.metadata["Name"], d.version) for d in distributions()))' > runtime-scan.txt
pip-audit --no-deps --disable-pip -r runtime-scan.txt
```

Before public release resolve or explicitly assess the remaining high-severity base-image findings with reference to Debian status, loaded libraries and the planned network and capability boundaries. Use a patched, scanned image digest for publication. Low and medium findings without a relevant attack surface can be reviewed on a recurring base-image maintenance schedule after the owner accepts the residual risk.
