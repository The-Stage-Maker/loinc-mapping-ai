# Architecture decisions

## Approved Phase 0 — November 24, 2026

- Use the existing repository root and Python 3.12.5 in `.venv`. Isolation prevents project installs from changing Anaconda. Only dependencies listed in PROJECT_SPEC.md are direct dependencies; their package-managed dependencies are recorded in requirements-lock.txt.
- Keep `src` as the specification's simple package layout. Shared `setup_checks` avoids duplicate UI/CLI checks. No framework or settings package beyond the approved dependencies is added.
- Config precedence is process environment, then local `.env`, then safe path defaults. No release version default is hidden in code. `.env.example` records the approved 2.83 setting. Settings exclude API secrets from diagnostic representations.
- Read official sibling files in place; no original is changed or copied. Header checks preserve field spelling and only read the first CSV record. Full import validation belongs to Phase 1.
- The owner confirmed 2.83 (August 19, 2026), package Loinc_2.83.zip, 112,405 total and 69,651 laboratory concepts. Phase 1 must reconcile counts and capture hashes/version in an import manifest. Source: https://loinc.org/downloads and https://loinc.org/kb/loinc-release-notes. Provenance is owner confirmation, not an independently verified import.
- Model each order/result profile separately. A profile collection requires exactly the requested tracks. Unknown axes remain null; blank Method does not become a conflict. An explicit scale hint is deferred; the original AssayInput shape is retained for now.
- Candidate/review models define data contracts only. Their validation does not prove official database membership; the future retrieval boundary must enforce that. Human review cannot be disabled. Submission readiness will be separate from mapping outcome.
- ORDER_OBS remains supporting metadata and cannot be the sole exclusion reason. The outcome text is “No defensible match was found.”
- API model and budget decisions remain deferred. No AI calls, candidate retrieval/scoring, database import, or workbook generation are included in Phase 0.
- Future release changes use configuration and import manifests, not constants scattered through application logic. Automatic release updates remain outside capstone scope.

## Planned validation boundaries

The loader checks file/header compatibility; Pydantic checks data shape and basic
cross-field consistency; the future importer establishes official membership and
release provenance; future scoring evaluates semantic compatibility. These checks
answer different questions and must not be presented as interchangeable.

The model behavior follows [Pydantic model documentation](https://docs.pydantic.dev/latest/concepts/models/).
The UI smoke checks use Streamlit's built-in
[AppTest](https://docs.streamlit.io/develop/api-reference/app-testing), which executes
the screen without requiring a separate browser-testing dependency.
