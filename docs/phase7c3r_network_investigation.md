# Phase7C-3R — Offline investigation of attempt33

December10,2026. **Most specific supported cause: execution-environment mismatch. The batch was launched inside Codex's network-disabled sandbox, unlike the network-enabled Streamlit server processes used for successful31/32.** This is a strongly supported explanation of the connection failure, not proof of its exact syscall or transmission stage. No external request, API call, probe, test, code change, grant, spending, commit or push occurred during this investigation.

## Evidence

|Evidence|31 /32|33|
|---|---|---|
|Initiation|Owner actions in existing Streamlit sessions|Prepared CLI batch via exec_command|
|Recorded server/command launch permission|Both server launches explicitly used require_escalated|Batch launch omitted sandbox_permissions; default workspace sandbox|
|HTTP result|200 /200|Unavailable|
|API request ID|Present /present|Unavailable|
|Model/completion|Pinned snapshot, completed /completed|No returned model or completion metadata|
|Elapsed provider time|5.856497 /5.288655 seconds|0.208376 seconds until failure|
|Diagnostics|complete /complete|transport; network category|

The existing local Codex session record was inspected as structured data, extracting only timestamps, entry/port and permission metadata; no raw history, credentials or environment dumps were exported. Relevant launch records:

- December9,22:20:53.897 UTC: app_capstone_rag.py, port8504, require_escalated (after an earlier default launch attempt).
- December9,23:45:16.132 UTC: app_capstone_notice.py, port8505, require_escalated.
- December10,22:08:41.632 UTC: final_v4 execute-ad batch, default sandbox; no escalated launch requested.

Those findings refine the environment comparison; the earlier preliminary metadata scan did not recognize quoted sandbox_permissions keys, so only the corrected structured-key inspection is authoritative.

Current matching command environment explicitly reports CODEX_SANDBOX=seatbelt, CODEX_SANDBOX_NETWORK_DISABLED=1 and workspace permission profile. The execution configuration also declares network access restricted. These indicators describe the sandbox boundary, not API credentials. Same repository .venv, pinned model, shared SDK transport, model/rates and unchanged restored environment settings were used;31/32's successful API responses show that the earlier server process path could reach OpenAI. They do not prove current unrestricted-terminal connectivity or API availability today. No live connectivity check was made.

The omission of network-enabled execution permission is therefore the identifiable operational error. A network-disabled process failing rapidly with SDK APIConnectionError is consistent with local connection/DNS denial. There is no evidence of a semantic/schema problem, HTTP authentication/quota/model error, API rejection or service outage.

## Transmission uncertainty and retained evidence

classify_error maps openai.APIConnectionError to network. The shared provider deliberately persists sanitized category/stage/HTTP/usage fields, then raises a new OpenAIProviderError without the original exception chain. The durable outcome identifies that wrapper, not an underlying errno, DNS failure, TCP/TLS exception or HTTPX transport phase. There is no captured assistant response or raw HTTP envelope for33.

**Classification:** failure during the transport/connection path, before any HTTP response was observed; most likely during local connection establishment because of sandbox confinement. The saved evidence does **not** conclusively distinguish DNS, socket creation/connect, TLS or a later lost-response path. It cannot prove zero application bytes transmitted or zero server processing. No raw connection trace or preserved underlying exception establishes that stronger claim. The network-disabled configuration makes pre-transmission denial likely, but absence of response/usage is not proof of non-transmission.

Accordingly retain the new$0.048 unknown-usage reservation. Do not infer zero cost from the short duration, null metadata, empty raw capture or configured network prohibition. Unknown metadata remains unknown rather than zero. Preserve the failed33 outcome and all prior evidence exactly.

## Minimum corrective action and remaining49 plan

No continuation is authorized now. A future separately approved correction must address **two** concrete requirements:

1. **Execution environment:** run the exact guarded remaining batch in an explicitly approved network-enabled process, using the applicable require_escalated permission or the owner's normal local terminal. Do not disable TLS/security checks, alter endpoint/model/prompt, add retries or perform preliminary probes. A sandbox environment variable must never be edited to pretend that network permission exists.
2. **Exact continuation admission:** the current immutable32-baseline controller will reject critical33 on every continuation check. Do not reuse the closed grant, relabel33 as ordinary, erase its started/outcome files, release its hold, reset the ledger or bypass continuation(). A narrowly versioned execution-only successor must bind the exact33-row history, original preparation/pins, failed33 record/hash and an explicit owner acknowledgement of the retained unresolved reservation. Admit only original AD slots[1:] with unchanged canonical fingerprints/inputs/policies. This needs a separate offline correction and new expiring49-slot AD authority/consent; no final-v4 clinical/evidence/ranking/evaluation metric policy change is necessary or proposed.

Fixed next slot is **D EVAL-16/result, attempt34**. Continue original order through attempt82; remaining counts are **24 A +25 D =49 requests**, at most49×$0.048=**$2.352**. Attempt33 A EVAL-16 remains the one failed observation in the original25 A denominator; it is never retried or replaced. Critical future failures still stop; ordinary failures remain observations. No E request, alternative case or unused-slot substitution is admitted by this plan.

The continuation must retain both unknown holds as explicitly acknowledged immutable historical accounting, not falsely reconcile them. A newly bound allowance to proceed despite a retained hold is distinct from permission to release it. New requests must still reserve/settle atomically, obey exact sequential counts, reject all duplicate keys, persist actual responses/outcomes and close gates/authority on exit. First network-enabled request is the next legitimate D slot, not an authentication probe or attempt33 replay.

After all remaining slots, original total AD counts remain25 A /25 D, including33's failure; all frozen denominators/reference labels and failure accounting remain unchanged. Only then may the fixed E opportunities be prepared from exact current D contexts; EVAL-09 remains its predeclared skip. E execution still requires separate approval. Any further network or accounting uncertainty stops again without automatic resend.

## Preserved current state

Ledger **33 attempts /26 successful /7 failed /0 pending**. Known estimated cumulative cost$0.16262625; historical unknown hold$0.024 plus33 hold$0.048 =**$0.072 retained**. Remaining scoped estimated budget$4.76537375; worst-case remaining49 reservation would leave$2.41337375 without releasing either hold. These are local estimates, not reconciled OpenAI billing.

Both Live gates remainfalse. AD permission is closed, E is unauthorized, and no new grant exists. No ledger or execution artifact was changed in this investigation. The actual OpenAI usage/charge for33 remains unresolved; any hold reconciliation requires separate authorization and reliable evidence. Stop for owner review before either corrective implementation or remote execution.

## Addendum — owner-authorized connectivity comparison on home Wi-Fi

December10,2026. Owner added that attempt33 occurred while connected to a mobile hotspot and authorized a minimal, non-billable current connectivity check from both environments. That historical network change is a plausible additional factor; no current test reconstructs the former hotspot state.

An ephemeral diagnostic script outside the repository performed one DNS lookup and, only if that succeeded, one TCP/TLS connection and one bodyless unauthenticated GET to https://api.openai.com/v1/models per environment. No API key was read/sent by the diagnostic, no laboratory evidence or inference was sent, no redirects/retries occurred, and no SDK/model execution or evaluation grant was used. TLS used the installed certifi trust bundle with normal hostname/certificate verification. Response bodies were not reported.

|Current home Wi-Fi test|Default Codex sandbox|Explicitly approved require_escalated process|
|---|---|---|
|DNS|FAIL: socket.gaierror, errno8|PASS:4 resolved address records|
|TCP443|Not tested because DNS failed|PASS|
|TLS|Not tested|PASS:TLS1.3, certificate/hostname verified|
|HTTPS|Not tested|PASS:401 Unauthorized, expected without Authorization header|
|Diagnostic elapsed time|0.002s|0.333s|

The network-enabled process retained CODEX_SANDBOX_NETWORK_DISABLED=1 in its inherited environment despite demonstrably working network access. Therefore that variable alone is not proof of enforced confinement; the actual tool permission and observed behavior matter. The controlled pair now directly establishes a DNS/connectivity difference between default and approved execution on the same current home network.

Reassessed conclusion: sandbox-specific DNS access is a demonstrated present barrier and a strong explanation for the default-process attempt33 connection failure. Home Wi-Fi currently supports OpenAI DNS/TLS/HTTPS from the approved process. Historical hotspot instability/restrictions remain possible contributors to33; no preserved underlying exception or historical trace can establish its exact phase or rule out transmission. Neither current401 nor current DNS failure retroactively proves zero charge for33, credential validity, inference availability, quota or successful future evaluation.

The minimum launch correction remains an explicitly approved network-enabled process. The separate continuation-admission correction remains necessary because the current controller properly blocks on critical33. No retry or continuation occurred during these checks. Ledger, environment and frozen Phase7C-1 protocol remained byte-identical;33 attempts, zero pending, both unknown holds totaling$0.072 preserved, both Live gatesfalse. No application/repository code changed. Stop for review.
