# QueueTrace Sentry Challenge - Angle C Result

## Angle

C: demo video script, max 2 minutes, plus exact recording steps and the
required Sentry screenshots. No posting, submission, or account creation
was done.

## What was done

- Read the assignment file and the public repo README and agent CLI
  (`--mode buggy|fixed`, optional `--notes`, stats printed as JSON).
- Used only the verified numbers from the brief for the fixed run
  (5 model calls, 4 tool calls, 1 tool error, 2,315 input tokens,
  7.19 seconds, tests 3/3). Every buggy-mode and Sentry-side number is a
  `[ANGKA DARI TRACES]` slot to fill from the real traces at record time.
- Wrote a timed narration script (about 260 spoken words, roughly 1:55)
  ordered as: buggy terminal run, Sentry traces, fixed run, comparison.

## Evidence

- Repo: https://github.com/cunong05/queuetrace
- Challenge: https://dev.to/challenges/sentry-2026-12-02
- Verified fixed-run figures from the brief: 5 model calls, 4 tool calls,
  1 tool error, 2,315 input tokens, 7.19 seconds.
- CLI verified from source: `python -m queuetrace.agent --mode buggy`,
  `python -m queuetrace.agent --mode fixed`, stats JSON printed after the
  answer. Sentry UI path from README: Explore, Agents, Conversations.

## Demo script (target 1:55, hard cap 2:00)

Narration in English. Numbers in brackets must be read from the actual
traces before recording; never estimate them on camera.

### 0:00-0:15 Hook (screen: README two-mode section)

"This agent turns messy work notes into a deadline queue. It worked, but
it was quietly wasting tokens and retrying a broken tool call again and again.
Sentry Agent Tracing is how I caught it. This is QueueTrace."

### 0:15-0:40 Buggy run (screen: terminal)

Command: `python -m queuetrace.agent --mode buggy`

"Here is the first version. Every loop resends the full raw notes to the
model, and when the model calls parse_date with an impossible date,
2026-13-40, the agent keeps retrying it (capped at 3 retries so the run finishes). The answer still looks
fine. The waste is invisible from the terminal."

### 0:40-1:10 Sentry traces (screen: Sentry, Explore, Agents, Conversations)

"Now the traces. Each run is a conversation. Open the buggy one and the
waterfall tells the story: chat spans repeating with growing input
tokens, [ANGKA DARI TRACES] model calls, [ANGKA DARI TRACES] input
tokens total, and the broken parse_date tool call retried
[ANGKA DARI TRACES] times, each failure marked on its span. That is the
bug, measured, not guessed."

### 1:10-1:35 Fixed run (screen: terminal, then Sentry fixed conversation)

Command: `python -m queuetrace.agent --mode fixed`

"The fix follows the traces: dedupe the notes before the model sees them,
keep history compact, and never retry a failed tool call. The verified
fixed run: 5 model calls, 4 tool calls, 1 tool error, 2,315 input
tokens, 7.19 seconds. In Sentry, the fixed conversation is visibly
shorter, with no repeated chat spans."

### 1:35-1:55 Comparison and close (screen: both conversations side by side or stats JSON)

"Same notes, same answer quality. Buggy: [ANGKA DARI TRACES] input
tokens and [ANGKA DARI TRACES] seconds. Fixed: 2,315 input tokens and
7.19 seconds. Tracing did not just find the bug, it priced it. That is
QueueTrace, traced end to end with Sentry."

## Recording steps

1. Before recording, run both modes once with the real DSN and Groq key
   set, confirm both conversations appear in Sentry under Explore,
   Agents, Conversations, and write down every `[ANGKA DARI TRACES]`
   value from the spans. Replace the slots in the script with those exact
   numbers.
2. Prepare windows in order: README, terminal (large font), Sentry
   Conversations list, buggy conversation waterfall, fixed conversation.
   Hide the DSN, API key, and any personal data from every frame; never
   show the environment variables on screen.
3. Record in segments matching the timestamps above; cut together.
   Pause one second after each command finishes and after each Sentry
   page loads before narrating over it.
4. In the waterfall shot, click the broken parse_date span so its error
   and arguments are visible, then scroll to a repeated chat span showing
   token counts. Those two clicks are the proof moments.
5. Export 720p or higher, total under 2:00, check audio and that no
   secrets or notifications appear in any frame.

## Required Sentry screenshots (also for the DEV post)

1. Conversations list showing both the buggy and fixed runs.
2. Buggy waterfall with repeated chat spans and the retried broken
   parse_date span expanded, error visible.
3. A chat span detail showing input token count in buggy mode.
4. Fixed conversation waterfall, visibly shorter, single tool error.
5. Stats JSON from the fixed terminal run (5 model calls, 2,315 input
   tokens, 7.19 seconds) as the comparison anchor.

## Files created

- `~/workspace/queuetrace-c/hasil-queuetrace-C.md` (this file).
- No repo files changed; verification was read-only on a throwaway clone.

## Risks and gaps

- Buggy-mode numbers are slots by design; the script cannot be recorded
  until a real buggy run's traces are read. If buggy mode retries without
  bound, confirm Angle B's cap lands first so the recorded run finishes.
- Sentry UI labels (Explore, Agents, Conversations) come from the repo
  README, not from a live Sentry session on this machine; unverified
  against the current UI. Check labels during the pre-record run.
- Token comparison is only valid if both runs use the same notes input;
  use the default sample notes for both, or the same `--notes` file.

## Integration suggestions

- Record after Angle B (bounded buggy mode) and Angle D (span verification)
  land, so the traces on camera match the final code.
- Reuse screenshots 2 and 4 in the DEV post next to Angle E's
  "what went wrong / how I fixed it" sections.
- Fill every `[ANGKA DARI TRACES]` slot from one paired buggy/fixed run
  and keep that run's conversation links for the post.

## Skills used and verification evidence

- Skills: demo_video_pipeline, demo_frontend_writeup_checklist,
  hackathon_workflow_verification.
- Evidence: repo cloned and CLI/README read; all fixed-run numbers taken
  from the brief verbatim; buggy numbers left as slots, none invented.
