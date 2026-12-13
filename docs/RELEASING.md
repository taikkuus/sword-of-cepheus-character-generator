# Release process

## Version and artifacts

The default `ARG FANTASY_VERSION` in [Dockerfile.fantasy](../Dockerfile.fantasy) is the application version. Native execution reads it and the image embeds the same value and OCI label. Update that line, the deployment example pin, and release notes together. The inherited `VERSION` file is for Traveller. Application version bumps do not change save schemas or rules profiles.

The standalone build labels its source, version, commit revision and software license. Its separate notices govern the rules content. The registry workflow produces `1.0.0-rc.1`-style tags and `sha-<full-commit>` tags. A stable version also updates `latest`. A candidate leaves `latest` alone. The workflow summary records the digest. Treat release tags as immutable for deployment and keep the digest for rollback.

## Checklist for an authorized release

1. Merge the reviewed candidate and confirm that CI passed on the tagged commit. Run desktop and mobile acceptance, including an existing browser library, a pending character, a JSON round trip, and the read-only image.
2. Refresh the Python and image vulnerability scans and resolve release-blocking findings. Review the proxy and host settings before allowing public traffic. [Security review](SECURITY_REVIEW.md)
3. Close the outstanding distribution and naming questions. Have the authorized project owner record licensing clearance and the scope of the release artifacts. [Licensing review](LICENSING_REVIEW.md)
4. After explicit release approval, create an annotated `v<version>` tag on the reviewed commit on `main`. Push that tag. Configure the `registry-release` GitHub environment with approval protection and confirm the workflow token can write only the intended package.
5. From `main`, manually dispatch **Publish Fantasy Lifepath image** with the matching version and authorization checkbox. The workflow verifies the tag is on `main`, builds the standalone image, and records the digest. Confirm an RC did not change `latest`.
6. For a public release, configure HTTPS and deploy the approved image digest. Verify `/healthz`, main app, Help, About, and a synthetic browser save. Check that legacy routes remain unavailable and that proxy logs omit character contents. Retest rollback with the old tag and the same origin.
7. After final release authorization, prepare the stable version, repeat the checklist for its tag, and create the GitHub release and any announcement from the approved notes. [Candidate notes](RELEASE_1_0_0_RC_1.md)

This repository currently prepares an AMD64 release. Include ARM64 only after the image and smoke test pass on a native runner or verified emulation.
