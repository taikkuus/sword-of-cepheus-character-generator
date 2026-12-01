# Fantasy lifepath character generator — Codex guidance

## Goal
Adapt avorial/MG-traveller-character-generator into an unofficial character creation app for The Sword of Cepheus, second edition. Preserve the guided lifepath experience, not Traveller-specific rules. Read `docs/PROJECT_BRIEF.md` before changing code. Work on the fork only; never deploy or push to upstream.

## Engineering rules
- Preserve the existing Python/FastAPI, Jinja2, vanilla JS and Docker Compose stack unless there is a demonstrated blocker. Avoid large rewrites and speculative multi-system abstractions.
- Treat the backend as the authoritative rules engine. Keep rules data separate from code; use explicit typed/validated effects and stable IDs. UI actions must display state, not independently resolve dice or mutate rules.
- Core 2e rules take precedence. The condensed guide is a secondary reference and contains explicit house rules. Label optional and house rules, persist selections in saved state, and never silently import Traveller or first-edition mechanics.
- Source each encoded table and nontrivial rule with document, edition and printed page. Track ambiguities in `docs/RULE_DECISIONS.md`; do not invent a resolution. Prefer a clearly marked manual/referee resolution when a source is unavailable.
- Inject RNG in tests; store dice, modifiers, outcomes and choices in a structured lifepath log. A resolved event, benefit, choice or completed term must not be applied twice, including after retry, refresh or import. Validate legal phase transitions and stale actions.
- Use a versioned, ruleset-specific save schema and distinct browser storage keys. Do not silently import or reinterpret Traveller saves. Round-trip all pending choices, flags, benefit ledger and event history.
- Do not commit source PDFs, extracted full text, publisher art, logos, closed content, credentials or deployment secrets. Preserve upstream MIT notice; separate rules-content license notices from code and verify OGL/CC attribution and Product Identity boundaries before distribution. Source references belong in an ignored `references/` directory for local work; cloud tasks without those files must not guess missing tables.
- Disable/remove the inherited Portainer deployment workflow before running Actions. Do not invoke upstream infrastructure. Keep Docker startup documented and independent of external services. Do not add external AI calls or visitor tracking to the MVP.
- Run the existing relevant test suite before and after changes, add deterministic unit/API tests and a browser smoke test when feasible. Report exact commands, pass/fail results, limitations and affected files. Never say tests passed unless executed.
- Work in reviewable milestones; do not expand scope beyond the current task. Do not change or publish remote state without explicit instructions.
