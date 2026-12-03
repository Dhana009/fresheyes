# fresheyes v0.4: the request comes from the person

**Status: Built (2026-12-03)** · Owner: the owner · Last checked: 2026-12-03

Built on branch `build/v0.4` from `main` (v0.3.0). Each step is small, tested, and committed on its own.

## Request

The owner, 2026-12-03, after a trial where the analyst character's requirements list missed three of their needs and
the review passed it: "the person is already giving right"; asked whether the gap is in the review's port or in the
callers; agreed: the calling agent still gives the work, the level and its checks; only "what the person asked" comes
from the chat.

## The problem

The first design's rule for a fresh reviewer's card, as the owner's knowledge bank records it (Unfold,
`reviewing-work/fresh-reviewers.md`, step 2): "The work is the only author text on it; the request comes from captured
sources." Prompt capture was cut in design review round 4 (`docs/design/review/r4-fixes.md`, c1-r3-break-2: it took
"ok"/"go" as the request and mixed in other sessions' prompts), and design.md ("Fresh eyes, kept fresh") made the
request "an explicit input to `review`": `--ask`, `--request` or the work's `request_from` section
(`fresheyes/request.py`). The agent being reviewed fills all three. When it leaves a need out, the intent reviewer has nothing to judge it against.

Evidence: onsamepage's analyst trial (`mods/onsamepage/defaults/personas/analyst/evals/fresheyes-asks-2026-12-03.md`):
three needs the person gave in later answers were missing from the list and from its Request section.

## The design

**One input changes: their_words.** Everything else the caller gives stays as it is (`--work`, `--level`, `--why`,
`--check`, `--fixer`, `--name`).

1. **Source, in order:**
   1. the person's messages in **this session's** transcript (below);
   2. else `--request FILE` (for runs with no chat: scripts, CI);
   3. else no request: the intent check is not run and the result carries the warning `no request from the person`.
      `--ask` and `request_from` are never used as the request.
2. **Which messages count** (code, no model): entries of `type: "user"` whose content is text and whose
   `origin.kind` is `human` (Claude Code 2.1.334 writes `promptSource: "typed"` for these). Left out: tool
   results, `isMeta`, `isCompactSummary`, `isSidechain`, local command output, plugin-sent prompts
   (`origin.kind: "plugin"`, `promptSource: "system"`), `fresheyes rule` lines, and messages of three words or
   fewer (the r2 fix for "ok", "go"), each cut at `request_chars` (default 4,000).
   **Which of them, by the work (the owner's yes, 2026-12-03, after a side note: "your chats run long and cover many
   topics"):** the *anchor* is the first tool call in this session whose input contains a work path (project-relative,
   as text, so Write, Edit, Bash and script calls all count). The window starts `request_before` (default 12; 6 in the reviewed plan, raised after a note that an analyst's talk can
   run longer than 6 real messages before it writes the list) of the
   person's messages before the anchor and runs to now; earlier topics are left out. When the window holds more than
   `request_messages` (default 30), it keeps those before the anchor and the newest rest, so the first ask and the latest steering both
   stay. With no anchor (a file not touched in this chat) it takes the newest `request_messages_no_anchor` (default 12).
3. **Finding the transcript.**
   * Automatic review: the Stop hook's input carries `transcript_path`; `hook_review` passes it to `review`.
   * `fresheyes review` run by the agent: the UserPromptSubmit hook (`hook_prompt`, already installed) records the
     session's `transcript_path` in the user's fresheyes folder, `sessions/<sha256 of session id>.json` (built there,
     not in the project's `.fresheyes/`, because a session may review work in another project folder); `review` reads it by
     `CLAUDE_CODE_SESSION_ID` (already read in `cli.py`). Only this session's record is used, so other chats never mix in.
4. **On the card:** `their_words` = `{"source": "your messages in this chat", "text": <the quoted messages>}`. The
   intent perspective is told these are the person's recent messages and may include talk about other things; it judges
   only what concerns this work. `--ask` text, when there are messages, is not put on the card (it is author text); the
   report shows it beside the person's words. The work's own Request section stays part of the work, so a Request that
   differs from the person's words is an intent finding.
5. **Every finding about the request quotes the person** (evidence before verdict). A perspective whose front matter
   says `quotes_request: true` (intent, asked) must give each finding an `asked_quote`: words copied from
   `their_words`. Code drops the finding when `asked_quote` is missing or not in `their_words` (runs of white space read
   as one space), as merge.py already drops a quote not in the work. The report shows the quoted line beside the
   finding, so a line about another topic is plain to see and quick to contest.
6. **Kept once per cycle**, as today (`cycle-<n>/request.md`), so later rounds judge against the same words.
7. **Setting keys added:** `request_before`, `request_messages`, `request_messages_no_anchor`, `request_chars`
   (settings.json, spec Settings table). Not on the hub.

**Trade-off:** the reviewer reads up to 30 messages (12 with no anchor) that may include unrelated talk, in exchange for never judging
against the author's retelling. **Alternative rejected:** make every caller pass the person's words verbatim; it lost
because every new caller would have to get it right, and the one being reviewed still decides what goes in.

**Known limits:** a need said more than 12 messages before the work was first touched is missed, and a message about
another topic inside the window can still be quoted; the report names the source, the window and the count, and every
request finding shows the person's line it rests on, so the person sees what was used.

## Found while reviewing this plan (not in v0.4)

* A ruling typed in a session whose project is not the reviewed project ("fresheyes rule …" typed in learning-mode for
  a review run in the fresheyes folder) is refused: "has no cycle". The UserPromptSubmit hook looks only in the
  session's own project. The owner's ruling was passed to the hook in the fresheyes folder by hand, 2026-12-03.

## Steps

| # | Step | Done means |
|---|---|---|
| 1 | Spec and design text | spec.md Card, Settings, Front door ("It passes no --request" sentence), Files (`sessions/`); design.md "Fresh eyes, kept fresh" and decisions.md updated; v0.4 folder holds this plan |
| 2 | Transcript reader | `fresheyes/transcript.py`, adapted from truescribe 0.1.1's `transcript.py` with credit; tests: typed message kept; tool result, meta, compact summary, sidechain, plugin prompt, rule line, "ok" each left out; missing or broken file reads as none; anchor found from a Write, an Edit and a Bash or script call; a message about another topic before the window never used; over 30 keeps the 6 before the anchor and the newest; no anchor takes the newest 12 |
| 3 | Session record | `hook_prompt` writes the session record; tests: written per session, a second session never read |
| 4 | Request order | `request.read` takes the transcript first; tests: chat words win over `--ask` and the Request section; no chat and no file: intent check skipped with the warning, `--ask` never used as the request; `--request FILE` used when no chat |
| 5 | Card, report, settings | build: `quotes_request: true` added to the front matter of the intent and asked perspective files; an `asked_quote` field added to the finding format and to those two prompts (the prompts tell the reviewer to copy words from `their_words`); tests: both files carry the flag, the finding format has the field, card `their_words` has the source label and quoted messages; the intent perspective is told they may include other talk; `--ask` is not on the card but shown in the report beside the person's words with source and count; the four setting keys read from settings.json; a finding from the intent or asked perspective whose `asked_quote` is missing or not in their words is dropped, one that quotes them is kept and the report shows the quote (tests cover both perspectives); `cycle-<n>/request.md` written once and reused in later rounds |
| 6 | Stop hook path | `hook_review` passes `transcript_path`; test: automatic review judges against the chat words |
| 7 | Review | the code reviewed by fresheyes at level medium; Blockers and Majors fixed |
| 8 | Proof | all tests pass; test that `--work`, `--level`, `--why`, `--check`, `--fixer`, `--name` behave as in v0.3.0; one live run: the analyst's trial list re-reviewed with the person's answers in the chat, and the intent reviewer flags at least 2 of the 3 missing needs |
| 9 | Release | version 0.4.0, tag, push, install verified; the owner restarts sessions to load it |
