# Test Report — The Daily Philosopher v0.2.5

## Static checks
- Python syntax compilation: run during package preparation.
- JavaScript syntax checks: run during package preparation.
- ZIP integrity: checked after packaging.

## Added regression tests (not executed in this build environment)
- Normal readers do not see `needs_revision` entries in `/api/archive`.
- Administrators see all stored entries, including non-verified and editorially withheld entries, in `/api/archive` with verification/editorial status labels/data.
- Administrators can filter archive by editorial review status.
- Normal readers cannot open a withheld daily entry, while administrators can open it for review.
- Administrator date navigation includes all stored entries, including entries not yet verified.

## Limitation
The package preparation environment does not have Flask, Flask-SQLAlchemy, or Flask-Login installed. Therefore pytest integration tests and a live app/DB run could not be executed here. The new tests are included in `tests/test_routes.py` for execution on the user's machine after installing requirements.
