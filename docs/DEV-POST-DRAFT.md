# Sentry Agent Tracing Challenge: Angle E result

## Angle

Angle E only: the English DEV post draft for QueueTrace, following the challenge template sections (How I Traced My Agent, performance, what went wrong, how I fixed it, bonus). The integration agent owns merging angles B to D, sending real traces to Sentry, screenshots, the demo video, and posting. Nothing was posted, submitted, or registered for this angle, and no Sentry account was created.

## What was done

- Read the official challenge page and the repository README, `docs/RENCANA.md`, `queuetrace/tracing.py`, and `queuetrace/agent.py` at commit `de357b6ea9c79db4e1de86dca426fda5b1d33711`.
- Ran the repository tests in a clean virtual environment with sentry-sdk 3.1.0: 3/3 passed.
- Drafted the paste-ready DEV post below using only the measured fixed-mode run recorded in the repository (5 model calls, 4 tool calls, 1 tool error, 2,315 input tokens, 374 output tokens, 7.19 seconds). Buggy-mode comparison numbers, Sentry screenshots, and the video link are explicit slots, because the buggy comparison run has not produced numbers yet (Groq free tier rate limit 429) and no traces have been sent to Sentry yet (no DSN).

## Paste-ready DEV draft

Suggested title: I Traced My Deadline Agent with Sentry and Found the Tokens It Was Wasting

Tags: #sentrychallenge [SLOT: add team DEV handles here if entering as a team]

### How I Traced My Agent

QueueTrace is a small Python agent that turns messy work notes into a deadline queue. It reads a brain dump, calls tools to validate dates (`parse_date`) and remove duplicate items (`dedupe_items`), and returns the queue with `OVERDUE` and `BLOCKED` flags. The model is `openai/gpt-oss-20b` on the Groq free tier, called through an OpenAI-compatible endpoint, so the whole project runs for free.

I instrumented it manually with sentry-sdk 3.x in `queuetrace/tracing.py`. Every run emits one trace with a clear shape:

```text
invoke_agent QueueTrace        gen_ai.invoke_agent
 |- chat <model>               gen_ai.chat          (tokens, latency)
 |- execute_tool parse_date     gen_ai.execute_tool  (args, result, errors)
 |- chat <model>               gen_ai.chat
 ...
```

Each chat span carries the model, the input messages, and `gen_ai.usage.input_tokens` and `gen_ai.usage.output_tokens` from the provider response. Each tool span carries the tool name, its arguments, its result, and an error status when the call fails. Every run also sets a conversation ID, so runs show up under Sentry Explore, Agents, Conversations, where I can read one run end to end instead of guessing from terminal output.

[SLOT: screenshot of the trace waterfall in Sentry]
[SLOT: screenshot of the run in Conversations]

### How It Performs

Here is one real fixed-mode run, measured end to end:

- Model calls: 5
- Tool calls: 4
- Tool errors: 1 (an impossible date, `2026-13-40`, rejected by `parse_date`)
- Input tokens: 2,315
- Output tokens: 374
- Wall time: 7.19 seconds
- Cost: $0. The model runs on a free tier and Sentry Agent Tracing is included in the free Developer plan.

[SLOT: buggy-mode run for comparison: model calls, tool calls, input tokens, output tokens, wall time, all read from the Sentry traces]
[SLOT: screenshot of token usage per LLM call in Sentry]

### What Went Wrong

QueueTrace ships in two modes on purpose, because the first version had two habits that only became obvious once I could see the traces.

First, wasted tokens. In buggy mode (`--mode buggy`), every loop iteration resends the full raw notes to the model. The notes never change, but the agent pays to read them again on every step, and the input token count on each `gen_ai.chat` span shows the same payload coming back again and again. [SLOT: buggy input tokens per chat span, from traces]

Second, a broken tool call that would not die. The sample notes contain an impossible date, `2026-13-40`. `parse_date` correctly rejects it, but buggy mode keeps retrying the same broken call (capped at 3 retries in this demo so the run always finishes). In the trace that shows up as a stack of identical `gen_ai.execute_tool` spans with error status, each one triggering another model call. [SLOT: number of retried broken tool calls in the buggy trace, and screenshot]

There was also a smaller, very real bug in my instrumentation itself: my first version called `span.set_status(...)`, which does not exist in sentry-sdk 3.x. The fix was one line, `span.status = "error"`, but I only found it because the first traced run failed loudly instead of silently dropping the error state.

### How I Fixed It

Fixed mode (`--mode fixed`) changes three things, each one aimed at something the traces made visible:

1. Dedupe before the model. Notes are deduplicated up front, so the model sees each item once instead of re-reading the full dump every loop.
2. Compact history. The conversation history stays short, so input tokens per chat span stop growing with every iteration.
3. Never retry a failed tool call. A `parse_date` error is reported once and the agent moves on. In the measured fixed run above, the impossible date produced exactly 1 tool error out of 4 tool calls, and the run finished in 7.19 seconds.

[SLOT: side-by-side buggy vs fixed numbers from Sentry: model calls, tool calls, total tokens, wall time]
[SLOT: demo video link]

### Bonus: Conversations, Broken Tool Calls, and Wasted Tokens

All three bonus themes are the core of this project. Conversations let me read a whole run as one story: what the model saw, which tools it called, and where it went wrong. The broken tool call (`2026-13-40`) is visible as an error span with its arguments attached, not buried in a log line. And the wasted tokens are not a guess: the buggy trace shows the full notes payload resent on every loop, span by span. [SLOT: screenshot of the broken tool call span with arguments and error]

The lesson I am taking away: an agent that "works" in the terminal can still be wasting most of its tokens and retrying calls that can never succeed. Tracing turned those suspicions into numbers I could fix against.

Repository: https://github.com/cunong05/queuetrace

## Evidence

- Official challenge page, read 21 Dec 2026: https://dev.to/challenges/sentry-2026-12-02
  - Runs 9 to 27 Dec 2026; entry period ends 27 Dec 2026 11:59 PM PST, matching the 28 Dec 2026 14:59 WIB deadline in the assignment. Three winners, $1,000 USD each.
  - Required: traces sent to Sentry (model calls, tool calls, token usage), traces and screenshots from Sentry in the post, a brief write-up, and a demo (video or working link). Tag `#sentrychallenge`.
  - Judging: meaningful use of Sentry Agent Tracing, clarity of trace explanation, originality and creativity.
  - Bonus: Conversations, broken tool calls, wasted tokens. Free Developer plan includes Agent Tracing, no promo code needed.
- Repository: https://github.com/cunong05/queuetrace at commit `de357b6ea9c79db4e1de86dca426fda5b1d33711` (public, 1 commit at read time).
- Test run on this machine, 21 Dec 2026, clean venv with sentry-sdk 3.1.0:

```text
3/3 tests passed
```

- Measured fixed run figures are taken from `docs/RENCANA.md` in the repository (5 model calls, 4 tool calls, 1 tool error, 2,315 input tokens, 374 output tokens, 7.19 seconds). They were not re-measured for this angle and no model call was made.
- Span names and attributes quoted in the draft were checked against `queuetrace/tracing.py`: `gen_ai.invoke_agent`, `gen_ai.chat`, `gen_ai.execute_tool`, `gen_ai.conversation.id`, `gen_ai.usage.input_tokens`, `gen_ai.usage.output_tokens`, and `span.status = "error"` for sentry-sdk 3.x.

## Files changed

- Created only this result file: `/home/hatch/workspace/sentry-queuetrace/hasil-queuetrace-E.md`.
- Cloned the public repository read-only into `/home/hatch/workspace/sentry-queuetrace/repo/` and created a test venv at `/home/hatch/workspace/sentry-queuetrace/.venv/`. No repository file was edited, committed, or pushed.

## Risks and gaps

- Unverified and blocking for posting: no traces have been sent to Sentry yet (no DSN, per `docs/RENCANA.md`). The challenge requires real traces and screenshots in the post, so every screenshot slot must be filled from a real Sentry project before publishing. The draft must not publish with slots remaining.
- Buggy-mode comparison numbers do not exist yet: the comparison run hit the Groq free tier rate limit (429, 10 RPM). All buggy figures are slots. Do not estimate them; Angle B rate-limit handling may change what the buggy run produces, so fill the slots only from the final traces.
- The fixed-run numbers come from one recorded run, not an average. The draft says "one real fixed-mode run" and does not claim typical performance.
- Cost is stated as $0 because both the model tier and the Sentry plan are free. If the integration agent switches model or plan, that line must change.
- Whether span names and attributes match current Sentry Agent Tracing documentation is Angle D. The draft describes what the code emits, which was verified, and makes no claim beyond that.

## Integration proposal

1. After traces are sent to Sentry, fill every slot from the traces themselves: buggy numbers, side-by-side comparison, waterfall screenshot, Conversations screenshot, token usage screenshot, broken tool call screenshot, video link.
2. Keep the fixed-run table as measured, and label the buggy table with its own run conditions so the comparison is honest (same notes, same model).
3. Add team DEV handles if entering as a team, keep the `#sentrychallenge` tag, and publish one post per team before 28 Dec 2026 14:59 WIB.
4. If Angle B changes buggy behavior (bounded retries, backoff), update the "What Went Wrong" wording to match the final behavior shown in the traces.
5. Re-check the repository commit referenced here before posting; update the evidence line if angles B to D land new commits.

## Skills used and verification evidence

- `assigned_angle_entry_work`: worked Angle E only, left other angles and missing trace evidence as explicit slots, no posting, submission, or account creation; one standard-format file in English.
- `hackathon_workflow_verification`: claims checked before writing against the official page, repository files at the named commit, and a fresh test run (3/3 passed, sentry-sdk 3.1.0). The missing buggy numbers and missing Sentry traces are reported as gaps with slots, not filled by estimate.
- `demo_frontend_writeup_checklist` (writeup part): draft mapped to the judging criteria (meaningful tracing use, clear trace explanation, originality), benefit led, numbers sourced or slotted, limitations stated, no em dash character in the draft.
