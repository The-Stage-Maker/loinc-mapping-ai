# Phase6D critical Demo-loading fix

December8,2026. Bounded fix to the existing capstone entry; no workflow redesign or feature addition.

## Reproduction and root cause

The exact load→Analyze path was reproduced at the client/server widget-state boundary. The old sample callback replaced `cap_data` but deleted keyed widget state. Streamlit keeps the identity of keyed text widgets stable when only their defaults change. Registration then returned the new server-side default without emitting the `set_value` instruction needed to update an already-mounted browser field.

Before the fix, the test name was nonempty in backend state while both name and directory widget messages had `set_value=False`. Simulating the browser's next submission with its still-empty displayed text values reproduced the owner's exact “Analysis failed or input is unsupported…” error. The source/Demo boundary correctly rejected those empty or altered inputs; retrieval/scoring was not the defect.

Previous AppTests read backend widget values and generated their next submission from those values. They did not check client update instructions or preserve the browser's prior empty text. Thus the 1,269-test historical run was real but did not cover this browser-state synchronization defect. AppTest results were insufficient release evidence for visible sample population.

## Minimal implementation change

Only `src/capstone/ui.py`'s sample callback changed. It explicitly assigns the sample values to both backing data and keyed widget state instead of deleting widget keys. It resets optional structured fields and selects Demo, ensuring the loaded fixture is exact even after earlier edits/Live selection. Existing invalidation/consent withdrawal remains intact. No provider, prompt, scoring, source-isolation, clinical rule, resource policy or authority changed.

## Verification

**23 necessary targeted/affected tests passed in23.06seconds**:

```sh
.venv/bin/python -m pytest tests/test_capstone_demo_loading.py tests/test_capstone_app.py tests/test_capstone_interactions.py tests/test_capstone_live.py -q
```

The two new targeted tests verify explicit text-field `set_value`/value messages, exact load→Analyze client submission, loading over edited optional/Live inputs, and immediate useful results. Affected tests cover decisions/retention/conflicts, no-confirmation discovery, corrections/stale-state, protected draft download, interaction accounting and prospective Live boundaries. The full suite was deliberately not repeated.

For the loaded fixture, local official-data comparison yields **2345-7**, ACTIVE, **92/100 experimental points**, **5/6 coverage**, with source-grounded explanations. It is the sole sufficiently supported candidate; the alternative list is not padded. Ninety-nine other pooled records remain unresolved or unsuitable and are retained in the analysis, with a bounded sample available in secondary details. Final decision controls select2345-7 but recording remains disabled until deliberate user attestation; no automatic decision occurred. No routine axis confirmations or informational-note forms are required.

These are protocol-level regression and actual Streamlit AppTest observations, **not actual browser verification**. Computer-use discovery reported that the browser access host was unavailable; native Chrome access timed out. No functioning local browser automation surface was available, so visible rendering in a real browser was not independently certified. No owner debugging or intermediate technical tests were requested.

## Preservation and binding

The real ledger is unchanged at30attempts/24success/6failed/0pending. Both Live gates remain false; no active extraction, Candidate Review or retrieval permission exists. The $0.024 historical unknown hold is unchanged. `.env`, the ledger, official source files and SQLite hashes match the existing protected baseline. All179 historical application pins match. Among the previous189 final-product pins, only `src/capstone/ui.py` changed; all other bound implementation/tests are preserved.

The original `phase6d_application_binding.json`, original full-suite results and historical evidence remain intact. The new [fix binding](phase6d_demo_fix_binding.json) records the changed UI and new regression test; its changed runtime fingerprint invalidates any old prospective plan automatically. No real permission was created. No API/external network request, spending, dependency installation, commit or push. Stop for owner review.
