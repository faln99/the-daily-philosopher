# Test Report — The Daily Philosopher v0.2.9

## Scope

- Administrator-only editorial workspace and revision history.
- Human-approved paraphrase update with immutable previous-text/source snapshots.
- Verified-primary-source gate and excerpt/source-link consistency checks.
- Optimistic concurrency check to prevent stale overwrites.
- Reader visibility of revised approved text.
- AI assessment for the old text is preserved in the revision snapshot and marked stale for the revised text. Original-language metadata is not modified.

## Automated checks performed in this build environment

- Python source compilation: PASS (all application and test Python files).
- JavaScript syntax check: PASS (`settings.js` and all existing static scripts).
- Template structural review: PASS (the new form uses unique element IDs and matching script selectors).
- ZIP integrity: PASS.

## Tests added but not executed here

The following pytest regression tests have been added to `tests/test_routes.py`:

- `test_admin_can_save_human_approved_paraphrase_with_immutable_history`
- `test_editorial_revision_requires_verified_primary_evidence`
- `test_editorial_revision_rejects_stale_previous_text`
- `test_reader_cannot_access_editorial_revision_workspace`

Full pytest/integration execution was not possible in this build environment because Flask, Flask-SQLAlchemy, Flask-Login, and Waitress are not installed and package download access is unavailable. The user's local Windows environment must run `pytest -q` after dependencies are installed.

## Data-safety notes

- The new table is created additively by `db.create_all()`.
- No existing daily-philosophy rows are changed during application startup.
- The approved Machiavelli paraphrase is prefilled only in the administrator UI; it is written to the database only after an explicit save and confirmation.
- Previous text, new text, reviewer ID/email snapshot, timestamp, approval note, previous editorial state/notes/reviewer, source URL, verbatim excerpt, edition, and AI assessment snapshot are stored per revision.
- AI semantic assessment remains advisory. The human approval does not assert that the original Italian wording or philological edition has been independently verified.
