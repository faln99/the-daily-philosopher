# The Daily Philosopher v0.5.0 — Test Report

## Scope

v0.5.0 adds Philosophical Knowledge Library & Comparative Intelligence while preserving the v0.4.0 daily-publication, research-intelligence, source-verification, and human-editorial workflows.

## Checks executed in the package workspace

| Check | Result | Notes |
|---|---|---|
| Python compilation | PASS | `app/*.py`, `run.py`, and `scheduler.py` compiled successfully. |
| JavaScript syntax | PASS | `node --check app/static/library.js` succeeded. |
| Jinja template compilation | PASS | All 10 HTML/Jinja templates compiled. |
| Library template HTML parsing | PASS | New `library.html` parsed without errors. |
| Knowledge Library helper tests | PASS | 8 tests passed for URL validation, relationship payloads, BCE/timeline validation, source-index filtering, and JSON arrays. |
| Static route/model/UI wiring tests | PASS | 3 tests passed for route registration, admin guards, new models, navigation, and frontend endpoint wiring. |
| ZIP integrity | PASS | Rechecked after ZIP creation. |

Targeted pytest result: **11 passed**.

## Safeguards included

- Relationship and timeline records are private/pending until an administrator approves them.
- Approval re-fetches the cited URL, checks the excerpt verbatim, classifies the source, and checks that linked entities are active/approved.
- Public overview hides relationships/timeline events whose linked philosopher or concept is no longer active/approved.
- Comparisons and original-text explorations are stored per user and cannot be read by other accounts.
- Historical facts, similarities, differences, and historical-context claims without valid source indexes are removed from the corresponding evidence sections.
- Interpretive readings are displayed separately as interpretations, not neutral facts.
- Comparison sources are labeled research references; search results/snippets are not automatically considered verified evidence.
- Original-work exploration sources remain unverified research leads until a separate source-verification process is completed.
- Collections are private per user. The API checks ownership/access to each referenced item before adding it.
- The daily publication and editorial approval workflows were not modified in their decision rules.

## Checks not executed here

The package workspace does not have Flask, Flask-SQLAlchemy, Flask-Login, or Waitress installed. Internet access is unavailable. Therefore the following have **not** been claimed as passing:

- Full application startup and Flask integration tests.
- Runtime database creation/migration against the user's existing SQLite or PostgreSQL database.
- Authenticated role/ownership tests through a live Flask test client.
- Live Gemini/Groq/OpenRouter or Tavily calls.
- Direct fetch and exact-excerpt approval for an actual relationship/timeline record.
- Windows launcher and scheduler runtime test.

The existing project tests remain included. Run the full suite after installing dependencies in the user's environment with `python -m pytest`.

## Upgrade safety

v0.5.0 adds six tables through the existing `db.create_all()` startup path:

- `intellectual_relation`
- `intellectual_timeline_event`
- `comparison_study`
- `original_text_exploration`
- `knowledge_collection`
- `knowledge_collection_item`

No existing table or archive is intentionally deleted or replaced. Back up `instance/` (or the database addressed by `DATABASE_URL`) before upgrading.
