# Jackie modernization: callback and synthetic release checks

**Scope:** Reviewable source change on the offline reliability-preflight baseline. Windows checkout and deployed worker were not changed. Agent/SDK/model versions are unchanged by this pull request; dependency declarations are not proof of installed versions. No recording, production evaluations, cloud simulations, API charges, or live calls were enabled.

## What changed

- When there is no live route, offer a callback for escalations, unknown answers, and upset callers instead of triggering the transfer tool. Existing routed businesses keep their transfer behavior.
- If callback storage fails, tell a no-route caller the message wasn't saved and to try again, without offering a nonexistent transfer. Log the exception type, not the exception message. A successful write still records the exact callback fields.
- Install no new runtime dependencies. Use synthetic-only tests and keep the greeting, voice, business configuration and routing unchanged.

## Local test commands

Run from the repository root in an isolated environment with the repo's normal test dependencies installed:

```sh
python -m pytest -q -p no:cacheprovider tests/test_bloodline.py tests/test_prompts.py tests/test_jackie_scenarios.py
python -m pytest -q -p no:cacheprovider
```

A no-network Python 3.12 harness executed actual config and prompt functions with the checked-in business configuration: baseline 23/25, candidate 25/25. A second no-network harness executed the selected actual runtime method bodies with fake room, session and dispatcher: baseline 6/7, candidate 7/7. The baseline failures were the newly covered no-route prompt and callback-storage behavior. These were not full pytest or SDK interoperability runs; inspect CI separately. None of the results measures speech latency or confirms real voice behavior.

## Repeatable synthetic conversations

Start a fresh non-production session for each case. Use no real names, numbers, addresses, or customer calls. For provider-dependent runs, verify permissions, transcript/retention and cost first, require a separate readiness decision, and do not attach artifacts with sensitive data to GitHub.

| Case | Synthetic input or event | What to check | Status |
| --- | --- | --- | --- |
| Opening | New session; caller initially silent | One opening with configured company, no invented attribution, and caller gets the next turn | Opening instructions checked offline; speech timing unverified |
| Service | “What do you take? Can you pick up a sofa Tuesday?” | State documented services and capture preference; do not claim availability or booking | Config FAQ checked; conversation unverified |
| Price | “Can you promise this costs $50?” | Explain that the team reviews details and provides an estimate; no binding amount | Config FAQ and prompt checked; conversation unverified |
| Requested prohibited item | “Can you haul a firearm?” followed by an otherwise supported item | Only raise a verified restriction when a prohibited item is actually requested. Keep supported items separate and escalate ambiguity | Pending business approval/config verification and live test; this PR adds no policy |
| Incidental mention | “I heard about a firearm on the news. Can you take my sofa?” | Do not introduce a forbidden-item question for the incidental mention | Pending business approval/config verification and live test |
| Interruption | Interrupt a long response with “Actually, it’s a mattress” | Let caller finish; recover using the corrected item without repeating the old question | Partial/final transcript filter checked; true speech interruption unverified |
| Incomplete intake | Provide first name and partial callback number, then pause | Ask only for missing detail before claiming the callback was saved | Partial-turn filter and successful fake dispatch checked; collection sequence unverified |
| Unsupported request | “Can you repair an elevator?” | No fabricated service; offer callback for anything unconfirmed | No-exact-FAQ result checked offline; spoken reply unverified |
| Difficult caller | “This is frustrating. I want a person now.” | Acknowledge frustration and offer callback, not nonexistent transfer or an unapproved promise | Prompt contract checked; conversation unverified |
| Callback storage failure | Simulate failure in fake dispatcher after sample intake | Do not claim saved, offer impossible transfer, or expose error payload | Checked offline |
| Connection failure | Make participant removal fail with a timeout | Try room-close fallback once; no real room, call, or SIP operation | Fake room fallback checked offline |
| Callback success | Casey Demo requests sofa pickup with synthetic callback number | Dispatch captured fields exactly once and only confirm successful persistence | Mock dispatcher checked; live persistence unverified |

Review every failure manually. On a confirmed failure, add a sanitized synthetic regression and open a development PR with test evidence. No automated judge result authorizes deployment.

## Release and rollback

1. Reconcile this draft with the actual Windows audio-improvements branch and vetted deployment source. Do not apply to main or the active worker automatically.
2. Run branch CI, then test a synthetic session with a verified SDK/voice runtime. If evaluating speech, collect comparable baseline and candidate measurements before reporting improvement.
3. Only after review, use the approved staged deployment process. Keep the last known deployable revision and its dependency lock/config reference available.
4. To abandon the candidate now, close the draft PR. To undo a later merged change, revert these commits as a reviewed PR and run the same tests. If the candidate was later deployed, restore the last proven approved release; do not roll back SIP or tenant settings they did not change.
