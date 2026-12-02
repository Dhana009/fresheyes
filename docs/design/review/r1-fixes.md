# fresheyes review, cycle 1, round 1: the repairs

**Documents:** docs/design/design.md and spec.md · **List:** docs/design/review/review-cycle1-list.md ·
**Date:** 2026-12-02 · **Repairer:** a fresh session, no history of the writing.

Counts: Blocker and Major (F1–F43): 43 fixed, 0 contested. Nits (F44–F58): 15 fixed (F55 in part). Needs the owner: 2.

Sizes: design.md 241 lines / 18,446 bytes → 342 / 29,579; spec.md 183 / 11,900 → 361 / 29,742. Most of the growth is
the states, rulings, merge and settings rules the findings asked to be written down; calibration was cut.

How the edits were grouped: F1, F2, F4, F5, F6 and F3 are one new States section in spec.md (a status per finding, a
state per cycle, an end-of-round order, a rulings table, a cycle cap). F7, F19 and F27 share one mechanism (the
UserPromptSubmit hook and one state layout). F13, F12 and F43 share the run folder and the step table.

| Id | Action | Where | How, or the evidence |
|---|---|---|---|
| F1 | fix | spec States ("End of a checking round"); design step 4, G3 | Fixed order: the cause finder runs inside the round (step 2), then the cap is checked (step 3); with the defaults the person gets the cause with the open findings. G3 reworded to say so. |
| F2 | fix | spec Formats (Break-check answer, The list), States; design step 1, step 3 | Break-checker findings on changed lines are "change findings" with ids `c<c>-r<r>-break-<n>`, joining the list as `open` and going through the same marks and checks; "frozen" now means no new discovery on untouched text; the break checker gets the pass-bar items so its item is known; duplicates of open findings are dropped. |
| F3 | fix | spec States, Settings (`cycle_cap`, `rewrite_share`), Formats (carried items); design step 2, G2, Risks | `cycle_cap` 2: two cycles in a row without a pass go to the person. Rewrite measured per round against the previous round's copy and only in `fixing`, so no wait is skipped and the round count never resets. Carried items defined. Risks row no longer says "none". |
| F4 | fix | spec States (Rulings table) | Each ruling has its target (finding or `cycle`), when it is accepted and its effect; `answer` carries text and code writes the cause entry; `close` → `closed_unresolved`; `extra_round` once per cycle, counts kept. |
| F5 | fix | spec States ("Finding status"); design step 2 | One state per cycle, one status per finding; a contest sets only its finding aside; contests go to the person when nothing else is open or at the cap. |
| F6 | fix | spec States | `incomplete` discards the round's answers, reruns on the next `review` without moving the round number, and goes to the person after `incomplete_limit`; an edited record goes to `waiting_for_person` (`record_edited`). |
| F7 | fix | spec The front door, Formats (Ruling), Files; design "What is locked" | There is no ruling command: only the UserPromptSubmit hook writes rulings, from the line the person types (`fresheyes rule <target> <id> <ruling>`), which names the target. A "person" that is an agent is listed under Not locked. |
| F8 | fix | spec Formats (Discovery answer) | Absence findings carry `words` (literal text) and `after_line`; code drops one whose words appear nearby, or has no words. |
| F9 | fix | spec Formats (Merge) | Duplicate rule, severity and evidence kept, verdict rule, quote normalising and id order written. |
| F10 | fix | design step 1, Alternatives, Risks | The Cursor quote now includes "Bugs flagged by only one pass were dropped; a validator model checked for false positives"; the design says it does not vote and why (research: "Real but rare problems found by one pass get dropped"), and the false-finding risk is in Risks. |
| F11 | fix | design step 3; spec Rulings (`block`) | Quotes the page's condition "unless it is a Blocker with evidence a check can run"; fresheyes runs no checks, so a late Blocker goes to the person, who may rule it in. Code decides "untouched" by the line diff (changed lines versus context lines). |
| F12 | fix | spec step table, Settings (`break_context_lines`); design step 3, Risks | One break check per round, on changed lines plus `break_context_lines` around them; "what it links to" removed; late finds are findings on the context lines; fix checkers get both whole round copies; a fixed finding is not rechecked. |
| F13 | fix | spec step table, Settings (`parallel`, `max_findings`); design "How many reviewers" | Round 1 is capped by `check`; fix checks are grouped into at most `max_runs` − 1 processes; `parallel` 3, so a round is about 3 × 300 s; a process keeps its most severe findings and the report says when it hit the cap. |
| F14 | fix | spec Settings ("The project layer only adds"); design G5 | Instead of a direction per key, the project layer gets a short list of what it may set; everything else is ignored and reported; `pass_blocking` only Blocker or Major; settings frozen per cycle. |
| F15 | fix | spec Settings (layers), The front door (`register`), Formats (plugins.json) | Plugins register their folder; layer order is `plugins.json` order; kinds and perspectives live in layer folders; `kinds.<kind>.<key>` overrides a kind file's key, stated in the intro. |
| F16 | fix (cut) | spec Settings, front door, phases; design Risks, Alternatives, Open questions | Calibration removed from v1: no ask needs it (decisions.md has none), and it failed open. Listed as an alternative and an open question, citing truescribe decision 0012. |
| F17 | fix (narrowed) | design "Kinds, perspectives and the knowledge"; spec Formats (Perspective), phase 6 | fresheyes ships only the requirements kind; truescribe registers its three kinds, built from its `skills/<kind>/spec.json` review points (which already hold ids and questions). Intent and whole-list questions written; role, rules and report shape are one shared file. |
| F18 | fix | design "Moving truescribe"; spec phase 6 | "Same verdicts" dropped; one switch criterion in both files (each document ends passed or with the person within the cap, and the owner reads the results); setting `reviewer`, its file and default named. |
| F19 | fix | design "Fresh eyes"; spec Formats (Card), front door | Their words are the person's last typed prompts, captured by the UserPromptSubmit hook into `~/.claude/fresheyes/sessions/`; no file the author edits; no capture → intent items reported `not_judged`. |
| F20 | fix (narrowed) | design "What is locked"; spec Formats (Round record) | Claim narrowed to careless edits; SHA-256 of the previous line, `""` first; edited record → the person. |
| F21 | fix | design step 5 | Now names the four changes made together and quotes "the post does not split which change did which"; labelled a vendor's report. |
| F22 | fix | spec Formats (Severities, Card `pass_bar.items`); design step 0 | Severities defined once and put on every card; the card lists the pass-bar items. |
| F23 | fix | spec Build phases | Claim changed to "each phase ends with its own tests passing; end to end from phase 4"; phase 2 uses the shipped kind file; `incomplete` test moved to phase 2; calibration gone. |
| F24 | fix (disclosed) | design Context, "How many reviewers" ("A change to the agreed loop"), Open questions | States the departure and cites both decisions: "3 fresh runs per perspective" and "depends on the amount of work" (decisions.md, Decisions); `runs` 3 in every row restores the agreed loop. Asked of the owner below. |
| F25 | fix | design G1, G6, "Kinds…" (From claude-mods); spec `check` | G1 names A8 and every kind must include `intent` (`check` refuses otherwise); G6 names A10, with what was taken from and left out of claude-mods, from the owner's claude-mods report (not shipped). |
| F26 | fix (narrowed) | design G8, "Kinds…"; spec Perspective, Cause entry | G8 now covers the loop's rules only and says the engineering is the design's own; NASA citations removed (no source in the research); the shipped copy rewrites `/references/` links to public addresses and ships only excerpts whose licence allows; private notes not shipped. |
| F27 | fix | spec Files ("Where fresheyes writes"), front door | State lives in `<project>/.fresheyes/targets/<target>/` with a `.gitignore`; every file placed; "only place fresheyes writes" replaced by the three places it writes. |
| F28 | fix | design Privacy; spec Settings (`secret_patterns`) | Copies stay unmasked (quote checks need them) and out of git; masking applies to reports and the chat line. |
| F29 | fix | spec "The self-check", front door errors | `fresheyes check --isolation` runs at first use per `claude` version and records the result in `isolation.json`. |
| F30 | fix | spec run folder, self-check | Scope is the run folder holding copies only, with `permissions.deny` for project and home, because read tools need no permission inside the working folder; the self-check tests a marker file outside the run folder. |
| F31 | fix | design Assumptions; spec self-check, `FRESHEYES_INNER` | The assumption now says the 0005 test covered CLAUDE.md only and plugins/hooks come from the docs; the self-check tests a CLAUDE.md marker and a hook marker; `FRESHEYES_INNER` cites 0005: "in case safe mode changes". |
| F32 | fix | design Assumptions; spec command note, phase 1 | Marked as not yet checked; the self-check and a phase-1 test require `claude` to accept both flags, else fresheyes refuses. |
| F33 | fix | design step 4, Alternatives | Now the gap between someone else's and its own error, quoting "a 64.5% Self-Correction Blind Spot" (Tsui 2025, abstract). |
| F34 | fix (disclosed) | design Non-goals, G4, Alternatives, Open questions | States that fixing stays with the author, quotes the owner's report, the research rule "never resume the writer's session to review or self-fix" and the page `repair-in-a-fresh-session`: "The fix itself may be made by the writer, but its check is fresh". Asked of the owner below. |
| F35 | fix | spec front door ("Gates"), Formats (Kind `gate`); design "How many reviewers", "Moving truescribe" | `turn_end` follows truescribe 0015/0016 (session-owned targets, background `asyncRewake`, one target per stop under 1000 s); exit 1 → hook exit 2, else 0; no round used while unmarked; gate `plugin` gives truescribe sole ownership of its gate. |
| F36 | fix | spec Formats (Kind, size); design "How many reviewers" | After a pass, size is the lines changed since the passed copy and round 1 reports only on changed lines. |
| F37 | fix | spec Formats | Added examples: break-check, cause-finder, fix-check, command output, front-door.json, plugins.json, severities; schemas and step prompts placed; calibration examples gone with calibration; defaults/settings.json holds exactly the table's keys. |
| F38 | fix | design Names (A target); spec front door | A target is one file, named by its project-relative path. |
| F39 | fix | spec intro | Python 3 standard library, Google style, unittest, `python3 -m fresheyes`, as truescribe decision 0014. |
| F40 | fix | spec Settings (`model_command`), Build phases | Fake model through `model_command`; tests added for contests, rulings, timeouts, late Blockers, cap versus cause, `max_findings`, effort cap, model choice, a second plugin's kind; every test names its harm. |
| F41 | fix | spec Formats (Carried items) | Carried items go straight onto the next list when their quote is still in the work, and are never shown to reviewers (research: "reviewers get the frozen bar, not a growing pile of past reports"). |
| F42 | fix | spec Formats (Cause-finder answer, Cause entry), Files; design step 4 | Proposal ids, `accepted` / `rejected: <why>`, storage in `causes.md`, `assumptions_from` defined; the design now states that "Checked" is the author's own and the next fix is still checked fresh. |
| F43 | fix | spec run folder, Card | The run folder holds copies of the work (same relative paths) and the knowledge pages; card paths are relative to it. |
| F44 | fix | design Names | Thirteen pages: twelve ideas and one case, plus `index.md`. |
| F45 | fix | spec Round record, front door | `state` example is `fixing`; exit codes cover every state (0, 1, 3, 2); the lock is defined. |
| F46 | fix | spec Card | "the five labels of the claude-way card, plus `pass_bar` and `knowledge`"; discovery gets `evidence-before-verdict`, not `find-once-widely`. |
| F47 | fix | design Assumptions | Conditions added: C++, two small models, search/replace edits; 9.9–16.5% for whole-file edits; no document figure. |
| F48 | fix | design Names ("Other names") | EARS, MAST, Zhao 2026, CL, P-053, safe mode, gate, the flat-handover example defined; NASA C.4 removed. |
| F49 | fix | design Context, Non-goals | C4.2 → C4.3 for "checks outside the worker's reach"; P-053 now links `what-goes-wrong-with-agents-details-2.md`, where its row is. |
| F50 | fix | design Assumptions | Klishevich now supports only "vary between runs"; the subset claim is labelled as resting on secondhand pooled-runs figures. |
| F51 | fix | spec intro | Process, settings and state modules are ported from truescribe, not rewritten. |
| F52 | fix | spec Settings | The effort cap `high` is not settable. |
| F53 | fix | spec Formats (Decision), step table | Evidence required for a contest only; a fixed finding is not checked again. |
| F54 | fix | design "How many reviewers"; spec front door | Command renamed `/fresheyes`; the claude-mods report records Claude Code's built-in `/review`. |
| F55 | fix (part) | spec States | Timeouts are checked by `review`, `status` and the SessionStart hook. No timeout added for `fixing` or `waiting_for_cause`: those wait for the author's own work, and `status` shows them. |
| F56 | fix (narrowed) | spec Perspective | The rename rule is dropped; `check` refuses duplicate ids, which needs no id history. |
| F57 | fix | design Observability; spec `status --stats`, `ended_by` | A command and a record field now produce the figure. |
| F58 | fix | design G2 | G2 now cites the owner's 2026-12-02 loop decision; A7 stays on G3. |
| F24-owner | fix | design "How many reviewers" ("A change to the agreed loop"), Open questions | The owner chose the size table on 2026-12-03 (decisions.md, Decisions: "Yeah, take your recommendations"); the paragraph now says so, and the open question is removed. |
| F34-owner | fix | design Names, G4, Non-goals, Overview, step 2, steps 3 and 4, "Fresh eyes", "What is locked", Alternatives, Open questions; spec command note, step table (fixer), Formats (step prompt, Fixer answer), States (fixer row), Settings (`fixer`, `steps.fixer`), phase 3 tests | The owner chose on 2026-12-03 (decisions.md, Decisions) a fresh fixer by default, with the author's session as the opt-in setting `fixer`: `author`. The fixer gets the five-label card, the findings marked "fix" and the work's copy; it may edit only that copy and code writes it back. A phase-3 test names the harm "the writer's session fixing its own work". |

## Needs the owner (answered 2026-12-03; see rows F24-owner and F34-owner)

1. **Runs per perspective (F24).** Your loop decision says "3 fresh runs per perspective"; your launch decision says how
   many "depends on the amount of work". The design uses 1, 2 or 3 runs by size. Keep the size table, or 3 runs always?
2. **Who makes the fixes (F34).** You reported "resuming the existing session and asking it to fix" as the problem. The
   design keeps fixing with the author and moves every check to fresh eyes, as the knowledge page allows ("The fix
   itself may be made by the writer, but its check is fresh"). Keep that, or should fresheyes start a fresh session to
   make the fixes too?
