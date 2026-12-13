# Deployment, upgrade and rollback

## Static hosting

The production candidate serves static files. Use the local commands in the [README](../README.md) before preparing a deployment. The default build uses `/fantasy-lifepath/`, the proposed path for `https://taikkuus.github.io/fantasy-lifepath/`. Choose `--base /` at an origin root, or specify the exact project path with trailing slash. Serve the output parent locally to reproduce that path. Use HTTP on localhost or HTTPS on a hosted origin so browser security features operate normally.

Run each release build in a fresh output directory. The artifact for GitHub Pages is the contents of `dist/site/fantasy-lifepath/`. It includes real settings, About and Help directories with index pages, licensing notices, a 404 page, and the same-origin WebAssembly and package assets. The host must serve JavaScript modules as JavaScript and `.wasm` as `application/wasm`. A reverse proxy can provide compression for text, JS and WASM. No rewrite is needed for application pages.

After release authorization, configure the new repository’s Pages source as **GitHub Actions**. Set reviewers on the `github-pages` environment where available. The **Fantasy static site** workflow verifies the generated site before running Pages deployment. Deployment requires manual dispatch from `main` of `taikkuus/fantasy-lifepath` with the publish input checked. Ordinary pushes and pull requests run verification. [Release checklist](RELEASING.md)

## Backups and upgrades

Before an upgrade, export a few representative characters and keep the last verified source commit or Pages artifact. Build the release and serve it at the same origin to preserve IndexedDB and generation settings. Reload, resume a completed and a pending save, perform one action, and re-export. The engine archive and runtime use a content-derived path and CSS/JS URLs carry the corresponding version token. An open tab can continue using its loaded worker. After an upgrade, reload tabs so all tabs use the same build.

For rollback, restore the last verified artifact or revert the release through a regular main-branch PR and dispatch the reviewed build. Keep the hostname, scheme and port stable. Back up changes made since the prior build before rollback. If a later release adds a save profile unknown to the old one, use the matching release to open those exports. This candidate keeps all accepted profile identifiers and the existing schema.

Moving origins opens a separate library. Export JSON at the old address and import those files at the new address. Keep the old site available until completing this check. [Migration details](USER_GUIDE.md#browser-storage-and-privacy)

## Optional Docker fallback

The standalone FastAPI image remains available for local self-hosting, using browser-owned IndexedDB at `/soc2`. The current request and response flow sends character content to the rules server. From a checkout:

```sh
docker compose -f compose.fantasy.yml up -d --build
curl -fsS http://localhost:2027/healthz
```

For NAS testing, bind the app to loopback, or put its private Docker port behind a trusted reverse proxy. Terminate HTTPS at the edge, cap bodies at 1 MiB, bound request time and rate, and avoid request-body logging. Keep the service and origin stable for browser saves. The hardened image, read-only Compose settings, and health check remain appropriate. Prefer retaining a consistent private dice key across processes when running more than one instance. Never forward the legacy development save endpoints. If Tailscale is used, use Serve for tailnet-only access and reserve Funnel for an authorized public release after validating ingress settings, HTTPS and the current container scan. [Fallback risk and scan status](SECURITY_REVIEW.md)
