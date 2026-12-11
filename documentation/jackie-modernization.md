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


## Compatibility and tooling verification

An isolated Linux/Python 3.12 workspace had no `lk` on PATH before this pass. The official [v3.0.0 release](https://github.com/livekit/livekit-cli/releases/tag/v3.0.0) was installed locally after its SHA-256 matched the GitHub release asset digest. The project-scoped installer added ten [official Codex skills](https://docs.livekit.io/reference/developer-tools/livekit-cli/skills/) and wrote a project Docs MCP configuration. An isolated Codex profile listed the MCP as enabled; no existing Codex profile was overwritten. The public MCP initialized, enumerated its tools, and returned the Agent Evals documentation. This does not imply the Windows checkout was modified.

The same draft source was run in two disposable environments. Network sockets were blocked for pytest; fixture-only integrations were allowed. The initial runs produced **682 passed, 7 failed** with the same failing test names. After the Realtime import correction and providing a disposable, checksummed PowerShell 7.7.1 runtime for the launcher tests, **both runs passed all 689 tests**, with one blocked DNS-call warning per run. This did not test Windows Application Control, audio, or live SIP.

| Isolated verification lane | LiveKit Agents | OpenAI plugin | Noise cancellation plugin |
| --- | --- | --- | --- |
| Historical console SDK comparator (not a claim about today's deploy) | 1.8.11 | 1.8.11 | 0.2.3 |
| Current stable compatibility candidate | 1.9.2 | 1.9.2 | 0.3.3 |

The initial failures were the Realtime reasoning-option test and six launcher assertions where PowerShell was absent. Realtime's optional configured reasoning now uses the public OpenAI SDK type instead of a LiveKit implementation import. The reviewed tenant config does not set that option. The [candidate constraints](../constraints/jackie-modernization.txt) pin the tested SDKs for an isolated install, not the active worker. GitHub Actions and the actual Windows runtime were not verified; no live model, turn detection, or audio behavior was changed. No live latency change was measured. Measure median and p95 elapsed time from caller end-of-turn to first agent audio, alongside interruption recovery and callback success, on matched synthetic sessions before making performance claims.

## Cloud acceptance gates

- [Agent Evals](https://docs.livekit.io/testing/evals/) require Agent Insights, transcript recording, Python Agents 1.8.9+ and transcript-capable project access. The cloud project settings, plan, available quota, live worker version, and project permissions need authenticated verification. [LiveKit documents 30-day default Agent Insights retention](https://docs.livekit.io/testing/observability/insights/); verify project settings before turning anything on.
- Use deterministic checks and auto-fail criteria for critical rules whenever instrumentable. For subjective behaviors, capture each judge decision or have a human review disagreements. LiveKit documents three judges and majority choice aggregation; do not present the aggregate as unanimous or a ground-truth verdict. Critical disagreement, missing evidence, or an undecided result is a release hold.
- Test synthetic-only scenarios in a dedicated test session, with a known target agent and no tenant/routing changes. Do not enable customer audio or transcripts by default. In a separately approved production workflow, review a redacted failed session, reproduce it synthetically, submit a PR, run CI and require explicit operator approval before any deployment.
- This work incurred **no new provider charges**. [Published LiveKit pricing](https://livekit.com/pricing) includes different quotas for text/audio simulation and Evals; the actual project's allowance and any OpenAI or Telnyx usage are separate and must be checked before paid execution.

## Synthetic voice test isolation

LiveKit recording is not the only side-effect switch. The application’s [session finalizer](../receptionist/lifecycle.py) can persist transcripts and send configured notifications independently; dispatch context can include artifact paths. Before a modeled or spoken session, use a disposable configuration and fake recording, callback/intake, booking/CRM, email, and other dispatch destinations. Disable application transcript persistence or direct synthetic output to a temporary directory and delete it after review. Verify one intended write in the fake callback sink and zero writes or sends to real destinations. Keep GitHub fixtures synthetic and do not report runtime or project settings from static source alone.

For a voice latency comparison, measure on the caller side from the end of speech to the first reply audio received, as in [LiveKit’s benchmarking guidance](https://docs.livekit.io/reference/agents/benchmarking/#measure-response-latency). Report time to the initial greeting separately, plus interruption recovery, sample count, median, p95 and errors. Compare matched WebRTC sessions first without touching SIP. With Realtime server-side turn detection, [some instrumentation fields or events may be absent](https://docs.livekit.io/testing/observability/data/#end-of-utterance-eou); mark those as unavailable, never zero. Treat the voice run, cloud Evals, and production deployment as separate gates.

## Session-handler regression and branch CI

The synthetic test in `tests/test_jackie_call_session.py` invokes the registered `handle_call` entry point with the Bloodline job metadata. Before startup it replaces the model, voice bearer resolver, session, dispatcher, calendar access and lifecycle (including recording, persistence, intake notifications and email). It exercises the configured greeting request, partial/final caller input, late SIP attributes and a rejoining participant, overlapping recoverable model errors, pricing FAQ, callback dispatch and duplicate close notifications. The mock session simulates events; it sends no audio or SIP traffic. The pre-fix run scheduled the finalizer twice. A synchronous per-session guard now schedules it once. This does not establish cross-worker exactly-once delivery.

The existing PR workflow now uses a read-only token with checkout credential persistence disabled. Python 3.12 installs the candidate constraints; Python 3.11 retains the broad compatibility install. Both run the full pytest suite with external Python sockets blocked. The public repository uses standard hosted Linux runners. On prior head 83426fc, the API returned zero pull-request and push runs and listed zero registered workflows, although ci.yml existed on main and the draft. Repository Actions settings require elevated access (HTTP 403); the exact cause is unconfirmed. A branch push alone does not match the main-only push filter. A passing hosted PR run remains a release gate. No deploy job was added.
