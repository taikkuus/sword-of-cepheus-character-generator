# Fantasy Lifepath release procedure

Application SemVer is independent of save schema and rules-data profile. The current review candidate is `1.0.0-rc.2`. Update the shared version, changelog, release notes and site build together when preparing a new candidate. [Candidate notes](RELEASE_1_0_0_RC_2.md)

## Before the first public release

- [ ] Review and accept the integration PR. Export representative JSON backups and verify the latest native and static browser checks.
- [ ] Review the fantasy-only snapshot and independently build it at the proposed Pages path. Confirm the software, OGL, Section 15, SRD and complete runtime notices and inspect the actual artifact.
- [ ] Confirm the proposed project slug and description, the current security assessment for Pyodide and its compiled dependencies, and the publisher and third-party permissions review.
- [ ] Perform the [manual acceptance checks](MILESTONE_7_3.md#manual-acceptance) on a desktop and mobile browser. Include any browser the project will explicitly claim to support.
- [ ] Decide how to preserve and signpost the old fork. Create the independent repository from the snapshot once the owner authorizes it. [Transition procedure](SOURCE_TRANSITION.md)
- [ ] Obtain project-owner authorization for public hosting, release tagging and any separate announcement.
- [ ] Configure Pages for GitHub Actions in the new repository. Dispatch the reviewed main build with the publish input enabled. Confirm the deployed project path, direct subpages, notices, browser privacy and save import.
- [ ] Record the verified artifact/source revision and rollback procedure. Create a stable SemVer tag and release only after owner approval.

A verified site can also be served on a static HTTPS host from the same artifact. Container publication is a separate release decision with a fresh scan and operator review. [Deployment and rollback](DEPLOYMENT.md) · [Security review](SECURITY_REVIEW.md)
