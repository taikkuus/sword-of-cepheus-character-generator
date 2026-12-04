# Deploy Fantasy Lifepath

## Standalone release image

Once the approval and publication steps in the release checklist are complete, download [compose.release.yml](../compose.release.yml) from the approved version. It pulls `ghcr.io/taikkuus/fantasy-lifepath` and runs without a source checkout, database or save volume. Put the Compose file in a dedicated directory.

The default port is 2027 on loopback. For another binding use `FANTASY_PORT` and, where the network requires it, `FANTASY_BIND_ADDRESS`. Keep the public address unchanged over the life of a browser library. The release Compose configuration runs as UID 10001, applies a read-only root, drops all capabilities, sets no-new-privileges, and bounds CPU, memory and process count. It restarts unless stopped and includes a health check.

Create a private `.env` once. In a POSIX shell on a trusted deployment host:

```sh
umask 077
python -c 'import secrets; print("SOC2_DICE_KEY=" + secrets.token_hex(32))' > .env
printf 'FANTASY_VERSION=1.0.0-rc.1\nFANTASY_PORT=2027\n' >> .env
docker compose -f compose.release.yml config -q
docker compose -f compose.release.yml pull
docker compose -f compose.release.yml up -d
curl -fsS http://127.0.0.1:2027/healthz
```

Keep the dice key private and reuse it across upgrades, container replacements and replicas. If `.env` already exists, edit it without running the generation command again. Use the host’s secret store to supply the variable if preferred. An absent key gives a process-local key. That changes the dice for retries whose responses were lost across a restart. Already saved dice remain in the journal.

During release review run the source-build equivalent instead:

```sh
docker compose -f compose.fantasy.yml up -d --build
curl -fsS http://127.0.0.1:2027/healthz
```

## HTTPS and proxy

Terminate TLS at a reverse proxy and send requests to the app at the site root. For a proxy on the host, keep the default loopback port and forward to `127.0.0.1:2027`. For a proxy in Docker, join both services to the same private network and forward to `fantasy:8000`. Use an override file to remove the app’s published port when the proxy is its only entry point. Alternatively publish on a private interface and restrict it by firewall to the proxy.

Forward the original host and scheme. Trust forwarded headers only from the proxy. Set HSTS at the HTTPS edge after validating the domain and certificate. A starting public policy is a **1 MiB** body limit, **2 requests per second per client** on `/api/soc2/local/` with a burst of **10**, a **10-second** body read timeout and a **15-second** upstream timeout. Tune these after load testing, including for users behind shared IP addresses. Keep brief operational logs without request bodies, authorization material, character data or full origin URLs. Return `429` for excessive request rates. The app separately caps replay and returns `no-store` on its character APIs. [Security review](SECURITY_REVIEW.md)

## Update, rollback and stop

1. Ask players to export JSON backups before the cutover. Keep the same scheme, hostname and port. Record the current image tag and digest.
2. Set `FANTASY_VERSION` to the approved version, then run `docker compose -f compose.release.yml pull` followed by `docker compose -f compose.release.yml up -d`. Check health and resume one in-progress character. Avoid using a floating tag for a planned upgrade.
3. To roll back, restore the previous version and run the same Compose commands. If an exact digest is required, set the image reference in a local Compose override. If a future release changes schema, follow that version’s downgrade guidance and restore backups into the appropriate version.
4. Run `docker compose -f compose.release.yml down` to remove the running containers. It has no save volume. Browser backups and site storage are managed in the browser.

Changes to the origin open a different character library. Migrate older server saves locally and take JSON exports before moving the address. [Storage and migration guide](USER_GUIDE.md#storage-and-privacy)
