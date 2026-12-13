# Fantasy Lifepath 1.0.0-rc.2

Fantasy Lifepath is an unofficial Sword of Cepheus 2e Character Creator. The candidate moves character generation and validation into a dedicated browser worker while retaining the accepted rules and three-column interface. It includes the human and non-human lifepaths, optional generation settings, referee annotations, and browser-local character management.

The candidate preserves schema 2 and accepts the existing schema 1 Barbarian migration. Rules profiles `barbarian-1`, `human-2` through `human-6`, and `species-1` remain in place. Same-origin libraries carry forward. Across origins, export portable JSON on the old site and import it on the new one. [User guide](USER_GUIDE.md)

The static candidate is prepared for local acceptance and a separately authorized Pages release. The optional FastAPI/Docker fallback remains available for local testing. Older browsers, real mobile hardware and a public Pages URL require separate verification. [Milestone report](MILESTONE_7_3.md) · [Deployment](DEPLOYMENT.md) · [Release checklist](RELEASING.md)
