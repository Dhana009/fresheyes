# fresheyes, cycle 1, closing fixes (round 5, no re-review)

Date: 2026-12-03 · Fixer: a fresh session, no history of the writing. Items: [r4-results.md](r4-results.md).
The owner closed cycle 1 at the cap ("Now fix it properly. You already researched, you know the solution";
[decisions.md](../decisions.md), last row). Causes and the right bar: [causes.md](causes.md).
Line counts: design.md 376 → 386 (+10), spec.md 369 → 381 (+12); +22 together, within the 25 allowed.

**The bar used to sort.** Real: the approach or a key decision is wrong or missing, a goal or an ask in decisions.md is not
met, a claim is false, or design.md and spec.md contradict each other. Test: a case the documents leave unwritten that
the builder settles in code; it becomes one test line, "test (the harm it prevents)", in a build phase.

| Id | Real or test | Why this sort | Section, and how fixed (real) / the test line and its phase (test) |
|---|---|---|---|
| c1-r3-break-6 (partly) | test | the next state after one refused write-back case is a case the builder settles | Phase 3: "a fixer edit to any file but its copy is refused, its copy discarded, and the cycle left in a state `review` continues from (a fixer writing outside the target; a cycle with no next state)" |
| c1-r3-break-7 (partly) | test | a kill at one moment of the hook's run is a case, not a decision | Phase 4: "a hook killed after the fixer's write-back leaves the target and the round record agreeing (a target changed by a round the record discards)" |
| c1-r4-break-1 | real | a key decision was missing: either choice broke G2 (wakes for ever, or stalls) | spec Automatic review: one rule, a queue: a target is queued when written, when `decide` marks a finding, and when a ruling is recorded; the Stop hook reviews one queued target per stop, unqueues it, and wakes the writer at most once per change, decision or ruling. design "How many reviewers" says the same. Phase 4 test added |
| c1-r4-break-2 | real | a false claim: the design said the hub notifies the person, but the default path never did | spec On the hub: the controller appends every move into `waiting_for_person` (and every pass warning) to `~/.claude/fresheyes/notices.jsonl`; `hub.ts` sends one `hubNotify` each, whichever path ran `review`; phase 5 fixes which event reads it. design plugboard section says "whichever path ran the review". Phase 5 test added |
| c1-r4-break-3 | real | G5 broken: the hub's defaults loosened what a registered plugin set | spec Settings layers and On the hub: only values the person set count; a field equal to its default is read as unset. Phase 5 test added |
| c1-r4-break-4 | test | the behaviour is written (`parallel` is `max_runs` for the hook); what the person is told is a case | Phase 4: "a hook-started review with `parallel` set reports that the hook ran each wave at once (a hub switch that silently does nothing)" |
| c1-r4-break-5 | real | A8 (intent in every review) was silently skipped on the default path | spec Automatic review and Command output: the automatic path uses the work's `request_from` section; with none, intent `not_judged` is a pass `warning` that starts the chat line and report and wakes the writer; design "Fresh eyes" and step 3 say so. Phase 4 test added |
| c1-r4-break-6 | real | a passing cycle hid a Blocker from the person | design step 3: a pass with a late Blocker passes with a warning, said first and notified; spec Command output `warnings`, the Stop hook wakes on it, the hub notifies. Phase 4 and 5 tests added |
| c1-r4-break-7 | real | a dead end: the person could only retry or close a fix that needs room (G2's "with the person" had no way on) | spec Card: budget = lines + max(5, ⌈lines × `fixer_growth`⌉), doubled per `more_room`; States: repeated over-budget copies reach the person as `fixer_budget`; Rulings: new `more_room`. design step 2 trade-off updated. Phase 3 tests added |
| c1-r4-break-8 | real | design and spec contradicted: the fallback wrote into the user's own layer, a file spec's "writes nowhere else" did not list | design Assumptions and spec Files: the fallback file is `~/.claude/fresheyes/userconfig.json`, read as the hub's layer, never as the user's settings |
| c1-r4-break-9 | real | spec contradicted itself and design (Gates vs automatic review) | spec Gates: "`on_request`: the author's `review`, and with `auto_review` on the automatic review hook" |
| c1-r4-break-10 | real | design promised a field the spec did not have | spec Command output: `proposals`, this round's cause-finder answers, the author's input with `fixer` `author`; design G3 names both routes. Phase 4 test added |
| c1-r4-break-11 | real | the step prompt asked for what its schema forbids | spec Step prompts: the cause finder's job ends at "with evidence"; the route clause is cut |
| c1-r4-break-12 | test | the exact text match of an accident guard is a case the builder settles | Phase 4: "a session write into `.fresheyes/` or `~/.claude/fresheyes/`, and `rm -rf .fresheyes` with or without the slash, is denied, while a command naming only the project's `.claude/fresheyes/` is not (tampered or deleted verdicts or settings)"; spec Files now says "the `.fresheyes` folder", leaving the match to the test |
| Nit: phase 3 wording after a passed cycle | real (Nit) | the test claimed a full discovery after any cycle, which contradicts the small cycle after a pass | spec phase 3: "a cycle after one that did not pass starts with a full discovery" |
| Nit: "no other code" for the hub | real (Nit) | false beside `hooks/hub.ts` | design plugboard section: "with no code beyond the hooks module below" |
| Nit: scope table and G3 inexact | real (Nit) | the cause finder reads each try's copy; with `fixer` `author` the proposal goes to the author | design scope table: "the cause finder: also each try's copy"; G3: "the next fixer (a fresh one, or the author through the command output with `fixer` `author`)" |

## The two lessons, now in fresheyes

| Lesson | Where | What |
|---|---|---|
| 1. Severities are defined per kind (causes.md, cause 1) | design step 0 and "Kinds"; spec Formats (Severities, Kind key `severities`), `_common.md` line, Files, phase 5 test | defaults live once in `defaults/severities.json`; a kind file's `severities` replaces them and the card carries its kind's; the requirements kind keeps the defaults; a design-type kind counts an unwritten case as a Nit worded as a test line for the build, not a Major (Ubl's "implementation manual", truescribe's design-doc skill) |
| 2. New work during a cycle starts a new cycle (causes.md, cause 2) | design step 2 and the loop picture; spec States, the one rewrite row; phase 3 test | one rule on the existing rewrite path: a change since the cycle last left the target that is not a fix of a listed finding (anything but the fixer's write-back; with `fixer` `author`, a changed line more than `break_context_lines` from every finding marked fix), or more than `rewrite_share` changed, ends the cycle `rewritten` and starts a new one; the break checker judges fixes only |
