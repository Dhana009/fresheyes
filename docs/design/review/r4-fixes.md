# fresheyes, cycle 1, round 4 (extra round) fixes

Date: 2026-12-03 · Fixer: a fresh session, no history of the writing. Items: [r3-results.md](r3-results.md).
Changes approved by the owner at the cap ("See, I accept to what you told"; [decisions.md](../decisions.md), last row):
1 = late finds only noted, nothing carried between cycles, author-written cause entries cut (the cause finder stays);
2 = the request is an explicit input to `review`, prompt capture cut, locks described as accident guards;
3 = truescribe's move leaves this spec (phase 6 and `review_deadline_s` cut).
Line counts: design.md 345 → 340, spec.md 367 → 345.

| Id | Change | Section | How |
|---|---|---|---|
| F2 / c1-r2-break-1 (partly) | 1 | spec States (end of round, rulings); design step 3 | No late-Blocker hold exists any more: a late find of any severity is one report line, so no round can pass "with a late Blocker unruled". |
| c1-r2-break-14 (partly) | 1 | spec Formats (cause entry), Rulings, front door | The `answer` ruling, the cause entry and the `cause` command are cut, so no `Assumption`/`Checked` field needs a source; the cause finder's proposal goes on the next fixer's card and in the report. |
| c1-r3-break-1 | 1 | as F2 | Same cut; design and spec now agree that a late find never blocks. |
| c1-r3-break-2 | 2 | spec Card, front door (hook, `review --request`), Files, Settings; design "Fresh eyes", "What is locked" | Prompt capture and `prompts.jsonl` cut; the request is the `--request` file or the work's `request_from` section, shown first in the report and chat line; the ruling hook and write lock are called accident guards, and nested `claude -p` and other sessions are listed under "Not locked". |
| c1-r3-break-3 | 1 | spec Formats (list), break-check answer; design step 3 | Carried items cut: nothing passes between cycles, so no late find can block in a later cycle. |
| c1-r3-break-4 | 1 | spec Rulings (`overrule`, `block`) | The `block` ruling and late-Blocker overrule cut; with nothing carried, an overruled finding cannot return. |
| c1-r3-break-5 | 1 | design step 2, Risks; spec Formats (list) | A rewrite starts a new cycle with a full discovery and carries nothing; the Risks row now says so. |
| c1-r3-break-6 | 2 | design Assumptions, step 2; spec processes, States (fixer row), phase 3 | The assumption "the work changes only through the fixes" is dropped; each round's copy is the target as `review` finds it, and a target that moved while the fixer ran discards the fixer's copy and makes the round `incomplete` (no exit 2). |
| c1-r3-break-7 | 3 | spec processes, Settings, phase 4 | `review_deadline_s` cut with its kill rule and test; only the per-process `deadline_s` remains. |
| c1-r3-break-8 | 3 | spec phase 6 cut; design "Moving truescribe onto it", Kinds | truescribe's kinds and paths leave this spec and go to truescribe's own later design; here the general rule stays (a file two kinds match is refused and `check` names both). |
| c1-r3-break-9 | direct fix | spec "The run folder" | The break checker's `location` uses the work's own project-relative path and the line numbers shown in `changes.md`. |
| c1-r3-break-10 | 3 | spec phase 6 | The phase-6 row is cut; phase 5 proves `register` and the `plugin` gate with a stand-in plugin (G6, A3). |
| Nit (Bash lock matches the project settings layer) | direct fix | spec Files | The Bash text match names `.fresheyes/` and `~/.claude/fresheyes`, not the project's `.claude/fresheyes/` layer. |
| Nit (Major on a changed line under `pass_blocking` Blocker) | 1 | spec break-check answer | Any break finding that is not a change finding (context line, or below `pass_blocking`) is a late find, one report line. |
