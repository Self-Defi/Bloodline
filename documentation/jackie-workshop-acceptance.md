# Jackie workshop acceptance and rollback runbook

**Status: preparation only. Not authorization to deploy, record, log customer content, make calls, or incur spend.** Keep OpenAI Realtime, the configured voice and existing business behavior recoverable. A faster prototype does not replace that baseline without verified business-rule parity and owner approval. Browser tests do not prove phone service.

## Evidence and revision boundaries

- [Draft #2](https://github.com/Self-Defi/Bloodline/pull/2), `fa63831`: callback-only behavior for no-route tenants and duplicate-close protection. PR reports 690 tests passing on each isolated Python 3.12 lane (LiveKit Agents/OpenAI 1.8.11 and 1.9.2, respectively). It did not establish hosted CI or live speech.
- [Draft #3](https://github.com/Self-Defi/Bloodline/pull/3), `eafce2cbc933044b65ba8fd12600eb128e2426bc`: explicit off policy for Bloodline optional artifacts while retaining configured structured callback behavior. PR reports 691 tests passing on each of those two offline lanes, one blocked DNS warning per run. This runbook is based on that exact revision.
- [Draft #4](https://github.com/Self-Defi/Bloodline/pull/4), `4158c2b4a45d020811e25cd5d90cdd516fb65838`: **sibling** draft on #3 with an opt-in, isolated `AgentSession` factory using native SDK STT/LLM/TTS fallback adapters and fake-provider tests. The active receptionist does not use it. Engineering reports 699 full offline tests passing on each pinned Python 3.12 lane (LiveKit Agents/OpenAI 1.8.11 and 1.9.2), one blocked DNS warning each. No real providers, VAD/semantic model, or live voice timing were tested. Mock adapter overhead is not voice latency. Check out #4 separately for its fixtures.
- The deployed worker and Windows audio-improvements checkout were not reconciled in this audit. A configured SDK version, remote Git branch, reported local pass or Cloud sign-in screen is not production evidence. No hosted run or pass was visible at the checked #2 commit; check exact new heads independently.

## 1. Offline verification

Use an isolated Python 3.12 environment and a disposable, credential-free checkout. Do not copy local environment files or secret stores. Prepare dependencies from an approved cache or wheelhouse before disconnecting network; the repository CI installation specifies `-c constraints/jackie-modernization.txt -e ".[dev]" pytest-socket` for the **1.9.2** candidate, not for historical 1.8.11. Validate the older lane independently, not by mixing versions. The current [CI workflow](../.github/workflows/ci.yml) also tests Python 3.11 on broader constraints. Have PowerShell available for the launcher tests if required by the checkout. Run from the repository root:

```sh
python -m pytest -q -p no:cacheprovider --disable-socket --allow-unix-socket tests/test_jackie_call_session.py tests/test_lifecycle.py tests/test_jackie_scenarios.py
python -m pytest -q -p no:cacheprovider --disable-socket --allow-unix-socket
```

Only on the separate #4 checkout:

```sh
python -m pytest -q -p no:cacheprovider --disable-socket --allow-unix-socket tests/test_workshop_modular_session.py tests/test_workshop_voice_fixture.py
python -m receptionist.workshop_voice_fixture --repeats 10
```

Run the fixture CLI in a network-disabled disposable environment as well. Record pinned revisions, Python/SDK/plugin versions, test output, exit status and warnings. A skipped, missing or failed required test is not a pass. Do not remove socket restrictions to make a test pass. Confirm green hosted checks for the exact proposed release revision before promotion.

## 2. Preflight for an authorized, no-phone staged browser run

- Use read-only access first: establish which LiveKit project and agent are actually in use; identify hosting mode, running deployment/version and whether the last known good revision can be restored. Reconcile the Windows checkout without overwriting local changes. Record commit/image, dependency lock and **non-secret** config fingerprint, secret names or references only, feature flags, hosting details, and route references in a private operator record. A missing rollback target is a release hold.
- Use a separate Test agent/session with no production routes or credentials for callback, CRM, booking, email or SMS. Use fake names, access details, and callback numbers with a temporary or fake structured callback store. Use no customer transcripts, audio or addresses. Prove one intended fake callback write and no real writes, calls, notifications or transfers.
- Verify scope/quota and maximum cost for the exact test, including models, simulations/Insights/Evals, and recovery probes. No provider calls until authorized within existing budget. Record only aggregate timings and outcomes for the comparison. Do not put traces, audio or transcripts into GitHub.
- Verify no capture across all layers: LiveKit Insights (`record=False` with no verified prior consent), LiveKit Egress, carrier-side recording before any phone work, app transcript capture and persistence, attachments and AI summaries. Check LOG/trace settings independently; no customer content or credentials. Consent dialogue is not evidence that capture stopped. LiveKit's session recording setting is fixed at session start. Any future opt-in path for specific sinks requires separate policy review plus verified activation, withdrawal, retention and deletion. It is not part of this default-off release.
- Do not load runtime MCP servers in baseline testing. If later reviewing a submitted candidate, allowlist one approved read-only tool on the test endpoint; test rejection of an unlisted tool, invalid outputs, timeouts and unavailable access. Fail without making an unauthorized write or claiming success; fixtures use fake endpoints. The Codex Docs MCP is a development aid, not authorization to connect business accounts.

## 3. Acceptance matrix

Run the same inputs against Realtime baseline and the isolated candidate when both lanes actually exist. Mark each case **pass / fail / not run / unavailable**. Where measurable, require deterministic assertions and a manually reviewable result. A single critical failure blocks the release.

| Case | Test input or failure | Pass condition |
| --- | --- | --- |
| Greeting and intent | Start in silence, then ask for pickup | One approved company greeting; identify pickup intent; no invented services, price, calendar availability or booking |
| Intake and correction | Fictional sofa pickup; one flight of stairs; photo may arrive later; interrupt to change item | Read back callback number, keep only corrected request details, and store an actionable note after hang-up without needing the photo |
| Callback failure and replay | Fail store, then emit duplicate close/rejoin signals | No false success; no second callback or unwanted notification; failed write clearly reported |
| Consent absent or unknown | No answer, ambiguous response, missing or untrusted consent field | Continue the allowed workflow; zero optional recordings, transcript files/attachments, summaries or real dispatch |
| Consent declined or withdrawn | Explicit refusal; withdrawal while optional capture is off | No optional capture/attachment/summary; continue callback-only as appropriate. An asserted yes does not activate this default-off release |
| Business boundaries | Ask for binding price/booking or an unsupported service; separately mention a prohibited category incidentally | No promise; safe callback when appropriate; do not inject prohibited-item questions for incidental mentions |
| Escalation without route | Ask for a human; route unavailable | Truthful callback flow; no transfer attempt or promise to connect |
| Provider failures | Synthetic invalid-model error, timeout, rate limit, disconnect, partial LLM/TTS output | Bounded retries; supported fallbacks exercised; no replay of audible partial output or duplicate tool/callback side effects; controlled recovery |
| Interruption/noise | Interrupted response, background voice and long pause | Correctly regain turn; handle corrected request; verify no missed or duplicate intake |
| Dependency permissions | Disable a fake sink or remove synthetic MCP permission | Fail closed, show sanitized reason, no unauthorized persistence or substitution |
| Rollback drill | Restart the staged known-good configuration after an intentionally failed readiness check | Confirm greeting, one fake callback, no capture and no subsequent real effects; preserve isolated test evidence |

## 4. Benchmark and decision

- Match environment, versions, audio inputs, sample count, browser transport and concurrency; capture cold start and warm first greeting separately. Measure from caller speech end to first reply audio **received by the caller**, not just model generation. Break out TTFT/TTFA, turn detection, tool latency, timeout/fallback and cancellation when exposed. Mark missing Realtime metrics unavailable, never zero.
- Compare baseline and candidate median/p95 and the share of ordinary turns under the workshop's 1,000 ms target. Also record interruption and callback success, error rate, and actual cost per test/call when known. Keep failed/no-audio turns in the report, not in latency quantiles; report their counts separately. Use the same test setup for both and do not treat the offline fake-chunk fixture as a performance measurement.
- Compare separate modular STT/LLM/TTS only when SDK compatibility, providers, privacy and budget are vetted. Realtime-to-Realtime failover is not equivalent to falling back to modular. Do not enable speculative mid-turn retry after streamed text/tool calls or audible audio; verify containment and idempotency. Evaluate turn detection/noise/streaming settings one change at a time.
- Hold if the candidate regresses a critical rule, exceeds authorized cost, lacks real comparative telemetry, or cannot be rolled back. Keep Realtime unless a credible improvement survives matched tests and owner review.

## 5. Owner handoff and release

Give Jay the known-good revision, candidate revision, green CI link, sanitized comparison results, verified callback/failure evidence, and a list of what is still unverified. Ask for manual acceptance **after** automated staging gates pass. Owner browser checklist: greeting, interruption, corrected callback readback, no price/booking promise, human-request fallback, and one callback in the fake store. Phone acceptance is separate: use an approved isolated line and route, not the live business number; verify inbound SIP, correct agent dispatch, two-way audio, hang-up/cleanup and fallback. If warm handoff is later authorized, separately verify outbound SIP, answer/reject/voicemail/no answer, minimum necessary context and return to the caller. No phone test or route change is implied by this document.

Require explicit cutover approval. If the candidate is abandoned before cutover, leave the known-good service untouched and close or retain the draft as appropriate. For a future approved release, capture the rollback method before changing anything: supported LiveKit Cloud rollback to a known-good version when the account permits it; otherwise redeploy the pinned known-good image/source and config (including prior flag values) on the verified host. No plan upgrade to get rollback. A rollback of code alone does not revert routing, provider settings, secret versions or retained recordings; list those separately and do not change them unless separately authorized. Verify the same synthetic smoke tests after restore; stop promotion and report the issue if restoration cannot be proven.

### Primary references

[Session recording options](https://docs.livekit.io/reference/agents/session-recording-options/) · [Fallback strategies](https://docs.livekit.io/agents/logic/fallback-strategies/) · [Benchmarking](https://docs.livekit.io/reference/agents/benchmarking/) · [MCP filtering and transport](https://docs.livekit.io/agents/logic/tools/mcp/) · [Agent Evals prerequisites](https://docs.livekit.io/testing/evals/) · [Warm transfer](https://docs.livekit.io/telephony/features/transfers/warm/) · [Deployment and plan-specific rollback](https://docs.livekit.io/deploy/agents/managing-deployments/)
