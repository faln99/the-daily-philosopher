# Test Report — The Daily Philosopher v0.2.8

## Static checks
- All Python modules compile successfully with `compileall`.
- All JavaScript files pass Node syntax checks (when Node is available in the packaging environment).
- ZIP archive integrity checked after packaging.

## Added regression coverage
- Long Gutenberg text can be fetched beyond the former 100,000-character default by passing `max_chars=500000`.
- Chapter XVIII detection considers repeated table-of-contents headings and selects the chapter body containing the evidence markers.
- Source line wrapping is tolerated without changing or reconstructing the original excerpt.
- Both opening and closing evidence markers must be located within Chapter XVIII.

## Not claimed as completed
- Full pytest suite was not executed in the packaging environment because Flask / Flask-SQLAlchemy are unavailable there.
- Live Project Gutenberg fetch and live AI semantic review were not run from the packaging environment.
- A local mocked-fetch harness confirmed that a text source over 100,000 characters is retained when `max_chars=500000`, and the Chapter XVIII inspector finds the evidence after a long front-matter prefix.
- The user's Windows test is still required to confirm the live Project Gutenberg source-fetch path.
