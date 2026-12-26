# The Daily Philosopher v0.3.0 — Test Report

## Release scope

v0.3.0 adds Source Intelligence, Philosophical Diversity, Research Memory, and an administrator insights panel while preserving the v0.2.9 editorial revision ledger and existing archive model.

## Checks performed in the package-building environment

| Check | Result | Notes |
|---|---|---|
| Python syntax compilation | PASS | `app/`, `run.py`, `scheduler.py`, and `tests/` compiled successfully. |
| JavaScript syntax | PASS | Every `app/static/*.js` file passed `node --check`. |
| HTML template parsing | PASS | All Jinja/HTML templates were read and parsed by Python's HTML parser; this does not replace rendering with Flask/Jinja. |
| Research quality/diversity helper checks | PASS | 10 direct assertions using a stub for the research excerpt matcher. Covered tradition grouping, ranking, summary, exact excerpt quality tier, snippet-only handling, stable fingerprints, and bounded environment settings. |
| ZIP integrity | PASS | Archive CRC validation completed after packaging. |
| Full pytest suite | NOT RUN | Test collection stops because Flask is not installed in the package-building environment (`ModuleNotFoundError: No module named 'flask'`). |
| Flask route/database integration | NOT RUN | Flask and Flask-SQLAlchemy are unavailable in this environment. Regression tests are included for execution after dependencies are installed. |
| Live Tavily/AI provider calls | NOT RUN | No live API calls were made; provider behavior and model availability must be confirmed in the user's configured environment. |
| Windows startup/scheduler | NOT RUN | Must be smoke-tested on the user's Windows computer. |

## New test coverage included in the project

- Tradition-family inference and stable grouping for scheduling.
- Diversity ranking across recent philosopher, category, and tradition publications.
- Diversity summary counts.
- Source-quality tiers do not claim verification.
- Directly read primary text with a matching excerpt is ranked above snippet-only material.
- Source Intelligence endpoint is administrator-only and includes stored candidate memory.
- The dedicated Machiavelli source-verification route records its successful direct-source quality tier as `primary_text_with_matching_excerpt`.

## Important behavioral safeguards

- A source-quality tier is a research prioritization/description field, not a verification status.
- Search snippets alone remain insufficient for verification.
- Diversity only orders eligible philosophers; it never relaxes source or semantic evidence requirements.
- Conceptual duplicate rejection requires an identified prior proposition and medium/high AI confidence. Similar themes alone are not enough.
- Candidate memory is administrator-only and is never rendered as published content.
- Conceptual novelty comparison may add one AI request per otherwise eligible candidate when prior ideas exist; budget/quota usage can therefore increase.
- Existing daily entries, users, bookmarks, reading history, preferences, and editorial revision history are preserved by additive migration.
- Failure to find a sufficiently supported idea still results in no publication rather than fabricated content.

## Recommended installation smoke tests

1. Back up `instance/` or the external database configured by `DATABASE_URL`.
2. Upgrade from v0.2.9 using the README instructions and start the web app and one scheduler worker.
3. Confirm login, home, archive, bookmarks, Explore, and the v0.2.9 editorial revision history still work.
4. Open Settings as administrator and refresh Research Quality & Diversity insights.
5. Confirm the Machiavelli Gutenberg source, if present in the archive, appears in the primary-text matching source tier after its source verification has been run.
6. Run one controlled manual generation for a future test date only after backing up the database; inspect candidate memory, source tiers, diversity ordering, duplicate decisions, and the generation log.
7. Confirm ordinary readers cannot access the candidate-memory endpoint or administrator insights.
