# ADR and feasibility report · Browser execution

## Decision

Use a dedicated Pyodide worker for the release candidate. Native Python remains the rules implementation and regression reference. Keep the stateless FastAPI/Docker server for local fallback and migration testing. Review the supported interpreter and bundled dependencies before authorizing public distribution.

| Option | Complexity, correctness and maintenance | Performance, hosting and security |
| --- | --- | --- |
| FastAPI/Docker | Already accepted. Relatively small frontend change, with separate server build, patching and operations. Uses the same Python rules and journal. | Shorter startup and native execution. Needs a managed host, HTTPS, request controls and container patching. Character bodies cross the network during generation. |
| Python in a dedicated Pyodide worker | Shares the existing catalogs, Pydantic models, transitions, annotations, receipts and historical replay. Adds a build-time runtime lock and browser compatibility tests. | Larger startup transfer and cold compile. Action latency is suitable in measured desktop browsers and the UI thread stays available. Static hosting handles file serving. Saves and dice stay local. Review the full WebAssembly distribution separately. |
| JavaScript or TypeScript rules rewrite | Requires implementing, maintaining and validating a second rules and replay implementation or replacing the native one. High risk to historical profiles, event ordering, entitlements and journal validation. | Potentially smaller initial payload. The operational advantage would require proving parity for the full accepted lifepath. |

## Dependency and architecture audit

- The four fantasy engine modules and JSON catalogs remain unchanged. They use standard Python collections, JSON, `Path`, typed models and Pydantic validation. The worker unpacks the allowlisted archive into Pyodide’s in-memory filesystem so normal catalog reads still work.
- `soc2_service.py` owns schema validation, historical migration, replay, action processing and presentation. Both transports call the same functions. CPython 3.14.2 and Pydantic 2.12.5 with pydantic-core 2.41.5 work under pinned Pyodide 314.0.8. The native environment uses Python 3.12 and its native Pydantic.
- Jinja and FastAPI are confined to build-time HTML or native HTTP. The static package carries no Uvicorn, filesystem save routes, `fcntl`, legacy API, server HMAC key or Traveller modules. The tested Pyodide version requires module workers.
- The JS client sends JSON over a structured worker channel and applies the existing receipt and revision checks before an atomic IndexedDB write. Browser Web Crypto supplies action IDs. A per-action stream derives from the character ID, action revision and command ID. A replay uses recorded dice receipts. A pending request that loses its worker receives an error and can retry.
- The static artifact serves the runtime under `/fantasy-lifepath/` and has separate directories for Settings, About and Help. CSP is tested on localhost without custom response headers or cross-origin isolation.

## Proof of concept and measurement

The test exercises four complete lifepaths through the real worker. It compares 75 commands, characteristics, training, nested events, checks, retirement spends, traits, a Dwarf’s independent spell reward, a Revenant transformation, and save and presentation packets with native Python. It verifies Centaur adjustments and rolled scores survive species changes, after which the character can be completed and round-tripped. The static UI test also exercises setup and character management across reloads, JSON export/import and competing tabs. [Static smoke test](../tests/soc2_static_smoke.py) · [Parity paths](../tests/soc2_worker_paths.py)

These are the uncompressed HTTP object sizes for the entry page and cold boot on the local static server. They exclude additional page navigation, response headers and protocol overhead. A production host may compress eligible files.

| Resource | Bytes |
| --- | ---: |
| Pyodide loader, WebAssembly/JS, standard library and lock | 13,530,536 |
| Five Python wheels | 1,844,928 |
| Engine and catalogs ZIP | 82,942 |
| Entry HTML, CSS, app JS and icon | 324,117 |
| Total initial resources | 15,782,523 |

The harness reports time from navigation to the worker becoming ready on a cold profile and a fresh worker with eligible assets in cache. Typical operation latency is the median of the parity sequence and includes worker messaging and the browser driver.

| Browser and viewport | Cold boot | Cached boot | Create | Action | Replay |
| --- | ---: | ---: | ---: | ---: | ---: |
| Chromium 156, 1280 px | 7.18 s | 5.08 s | 22 ms | 52 ms | 65 ms |
| Chromium 156, 390 px | 6.77 s | 6.25 s | — | — | — |
| Firefox ESR 153.8, 1280 px | 8.07 s | 5.51 s | 12 ms | 21 ms | 19 ms |
| Firefox ESR 153.8, 390 px | 7.44 s | 7.85 s | — | — | — |

Chromium DevTools measured approximately 8.4 MiB used JavaScript heap and 37.3 MiB backing storage in the dedicated worker just after initialization. That sample omits tab, renderer and browser overhead. Firefox process memory was not isolated for this measurement. The timing samples vary with contention and reload behavior, as the 390 px Firefox sample shows. The hosted install could have additional download time.

A main-thread microtask completes while a replay request is queued, and the rules run in the worker. Local measurements exclude WAN latency and represent viewport emulation on desktop hardware. Long-history saves and browsers clearing cache can have different timings. Real mobile hardware remains a release acceptance item.
