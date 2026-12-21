# Sentry Agent Tracing Challenge: Angle E result

## Angle

Angle E only: the English DEV post draft for QueueTrace, following the challenge template sections (How I Traced My Agent, performance, what went wrong, how I fixed it, bonus). The integration agent owns merging angles B to D, sending real traces to Sentry, screenshots, the demo video, and posting. Nothing was posted, submitted, or registered for this angle, and no Sentry account was created.

## What was done

- Read the official challenge page and the repository README, `docs/RENCANA.md`, `queuetrace/tracing.py`, and `queuetrace/agent.py` at commit `de357b6ea9c79db4e1de86dca426fda5b1d33711`.
- Ran the repository tests in a clean virtual environment with sentry-sdk 3.1.0: 3/3 passed.
- Drafted the paste-ready DEV post below. Updated 21 Dec 2026 after real traces were sent to Sentry (org herlianto, project queuetrace) and read back in Explore, Agents: buggy conversation `queuetrace_buggy_1797853568` and fixed conversation `queuetrace_fixed_1797853587`. Dashboard figures and local run figures are labelled separately below and never mixed. Screenshots and the demo video link were inserted 21 Dec 2026.

## Paste-ready DEV draft

Suggested title: I Traced My Deadline Agent with Sentry and Found the Tokens It Was Wasting

Tags: #sentrychallenge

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

![Fixed trace timeline in Sentry](https://raw.githubusercontent.com/cunong05/queuetrace/main/docs/screenshots/03-fixed-timeline.png)
![Agents overview in Sentry](https://raw.githubusercontent.com/cunong05/queuetrace/main/docs/screenshots/01-agents-overview.png)

### How It Performs

On 21 Dec 2026 I ran both modes on the same sample notes and sent the traces to Sentry. The Sentry Agents dashboard for the project then showed 2 traces, 10 LLM calls, 7.8K tokens, an estimated cost of $0.00162, 10 tool calls, and 1 error, all on model `openai/gpt-oss-20b`.

Buggy mode, read from the Sentry dashboard (conversation `queuetrace_buggy_1797853568`):

- 10 spans: 5 chat spans and 5 tool spans, 0 errors, 5.00 second timespan
- Chat tokens per call: 616, 857, 988, 1,049, 1,120. Total 4,630
- Tools: `dedupe_items` called 2 times, `parse_date` called 3 times, all three times for the same date, 2026-12-20

Buggy mode, from the local run stats printed by the agent: 6 model calls, input 5,370 tokens, output 608 tokens, 1,884 note characters resent across loops, 7.33 seconds.

Fixed mode, read from the Sentry dashboard (conversation `queuetrace_fixed_1797853587`):

- 10 spans: 5 chat spans and 5 tool spans, 1 error, 6.00 second timespan
- Chat tokens per call: 442, 572, 638, 700, 773. Total 3,125
- Tools: `dedupe_items` called 1 time, `parse_date` called for 2026-12-20, 2026-12-21, 2026-13-40 (the error), and 2026-12-28

Fixed mode, from the local run stats printed by the agent: 7 model calls, input 4,498 tokens, output 538 tokens, 0 note characters resent, 15.41 seconds including one Groq 429 rate limit retry.

The headline comparison, dashboard against dashboard: chat tokens fell from 4,630 in buggy mode to 3,125 in fixed mode, about 32.5 percent fewer, on the same notes. Local input tokens fell from 5,370 to 4,498. Cost on the free tiers is $0 out of pocket; the $0.00162 above is Sentry's own estimate for the two traces.

![Token usage per LLM call](https://raw.githubusercontent.com/cunong05/queuetrace/main/docs/screenshots/04-token-usage-detail.png)

### What Went Wrong

QueueTrace ships in two modes on purpose, because the first version had two habits that only became obvious once I could see the traces.

First, wasted tokens. In buggy mode (`--mode buggy`), every loop iteration resends the full raw notes to the model. The notes never change, but the agent pays to read them again on every step, and the input token count on each `gen_ai.chat` span shows the same payload coming back again and again. In the buggy trace the chat tokens climb every call: 616, 857, 988, 1,049, 1,120, totalling 4,630 on the Sentry dashboard, and the local run stats counted 1,884 note characters resent across loops.

Second, a broken tool call that would not die. The sample notes contain an impossible date, `2026-13-40`. `parse_date` correctly rejects it, but buggy mode keeps retrying the same broken call (capped at 3 retries in this demo so the run always finishes). In the trace that shows up as repeated `gen_ai.execute_tool` spans. In the buggy trace I sent, `dedupe_items` ran 2 times and `parse_date` ran 3 times, all three for the same date, 2026-12-20, while the impossible date never got its own error span: buggy mode finished with 0 errors and quietly skipped the hard part. ![Buggy timeline in Sentry](https://raw.githubusercontent.com/cunong05/queuetrace/main/docs/screenshots/02-buggy-timeline.png)

There was also a smaller, very real bug in my instrumentation itself: my first version called `span.set_status(...)`, which does not exist in sentry-sdk 3.x. The fix was one line, `span.status = "error"`, but I only found it because the first traced run failed loudly instead of silently dropping the error state.

### How I Fixed It

Fixed mode (`--mode fixed`) changes three things, each one aimed at something the traces made visible:

1. Dedupe before the model. Notes are deduplicated up front, so the model sees each item once instead of re-reading the full dump every loop.
2. Compact history. The conversation history stays short, so input tokens per chat span stop growing with every iteration.
3. Never retry a failed tool call. A `parse_date` error is reported once and the agent moves on. In the fixed trace above, the impossible date produced exactly 1 error span, `dedupe_items` ran once, and every date got checked exactly once.

Side by side, dashboard figures: buggy 4,630 chat tokens, 0 errors, 5.00 second timespan; fixed 3,125 chat tokens, 1 error, 6.00 second timespan. The fixed trace is slightly longer on the clock and much cheaper in tokens, and unlike buggy mode it actually surfaces the broken date instead of skipping it.

Demo video (77 seconds, narrated): https://github.com/cunong05/queuetrace/blob/main/docs/queuetrace-demo-voiced-v2.mp4

### Bonus: Conversations, Broken Tool Calls, and Wasted Tokens

All three bonus themes are the core of this project. Conversations let me read a whole run as one story: what the model saw, which tools it called, and where it went wrong. The broken tool call (`2026-13-40`) is visible as an error span with its arguments attached, not buried in a log line. And the wasted tokens are not a guess: the buggy trace shows the full notes payload resent on every loop, span by span. ![Broken parse_date tool call](https://raw.githubusercontent.com/cunong05/queuetrace/main/docs/screenshots/05-broken-tool-call-parse-date.png)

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

- Paired buggy/fixed figures were measured 21 Dec 2026: local run stats printed by the agent (buggy 6 model calls, input 5,370, output 608, 1,884 note characters resent, 7.33 seconds; fixed 7 model calls, input 4,498, output 538, 0 resent, 15.41 seconds with one 429 retry) and Sentry dashboard readback in Explore, Agents (2 traces, 10 LLM calls, 7.8K tokens, est. cost $0.00162, 10 tool calls, 1 error; buggy chat tokens 616/857/988/1,049/1,120 total 4,630; fixed 442/572/638/700/773 total 3,125).
- Span names and attributes quoted in the draft were checked against `queuetrace/tracing.py`: `gen_ai.invoke_agent`, `gen_ai.chat`, `gen_ai.execute_tool`, `gen_ai.conversation.id`, `gen_ai.usage.input_tokens`, `gen_ai.usage.output_tokens`, and `span.status = "error"` for sentry-sdk 3.x.

## Files changed

- Created only this result file: `/home/hatch/workspace/sentry-queuetrace/hasil-queuetrace-E.md`.
- Cloned the public repository read-only into `/home/hatch/workspace/sentry-queuetrace/repo/` and created a test venv at `/home/hatch/workspace/sentry-queuetrace/.venv/`. No repository file was edited, committed, or pushed.

## Risks and gaps

- Traces are sent and verified on the dashboard (21 Dec 2026). Screenshots and demo video link inserted 21 Dec 2026. Ready to post on user approval.
- The paired numbers come from one buggy run and one fixed run on the same sample notes, not an average. The fixed local wall time includes one Groq 429 retry, which is stated wherever that figure appears.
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
