# fresheyes review, cycle 1, round 2: is it fixed? did the fixes break anything?

Date: 2026-12-02. Pass bar unchanged: Blocker and Major block. Snapshot: `r2/` (design.md, spec.md, and the diffs against `r1/`).
Checkers: 6 fresh fix checkers (one per group of findings) and 2 fresh break checkers (design.diff, spec.diff), general-purpose, effort high.

## Fix checks: 34 of 43 fixed, 9 partly (a first failed repair each)

| Id | Still failing |
|---|---|
| F2 | design step 3 promises "a late Blocker is put in front of the person"; the spec has no wait reason for it, and a round that passes closes the cycle before `block` can be ruled |
| F13 | no time budget: one gated `review` (fixer 300 s + 9 checks at 3 parallel + cause finder + retries) can pass the 1000 s background-hook limit |
| F14 | a project can add a new-named kind whose paths take over another kind's files; `kind_order` does not say which layer wins; `steps.<step>.model/.effort` lets it lower effort |
| F17 | truescribe's three kinds still have no paths, perspective split, `by_size` rows or `pass_blocking` for phase 6 |
| F19 | `their_words` is read from `~/.claude/fresheyes/sessions/`, outside the write lock; `CLAUDE_CODE_SESSION_ID` on a Bash call picks another session |
| F31 | design says the self-check tests that plugins stay out; the spec's self-check has no plugin marker |
| F37 | the default of `secret_patterns` is "common key and token patterns": no literal regexes |
| F40 | no test for masking by `secret_patterns`, nor for a cause finder answering `ask_person` then the `answer` ruling |
| F42 | no file holds the cause finder's proposals, which a cause entry must name |

## Change findings (problems the fixes created): 0 Blocker, 14 Major, 2 Nit

| Id | Where | Problem |
|---|---|---|
| c1-r2-break-1 | design step 3 / spec Rulings | (= F2) late Blocker has no path to the person; design and spec contradict |
| c1-r2-break-2 | design step 2 | the fresh fixer's copy is written back over the target with no check the target did not change meanwhile; the author's edits are lost; the assumption "the work changes only through the author's fixes" is now false |
| c1-r2-break-3 | design "Fresh eyes" | the last 3 typed prompts are often "ok", "go" or ruling lines; intent is then judged against the wrong request |
| c1-r2-break-4 | design "Moving truescribe" | the switch check cannot fail (every cycle ends passed or with the person by construction) |
| c1-r2-break-5 | design Risks + step 2 | "does not reset the round count" contradicts the spec: a new cycle starts at round 1; what persists is `cycle_cap` |
| c1-r2-break-6 | spec Files | the author can edit `~/.claude/fresheyes/` (sessions, isolation.json) and run `fresheyes register` to replace kinds; contradicts the Locked list |
| c1-r2-break-7 | spec States | after `record_edited` and `close`, the chain is still bad: the target fails for ever |
| c1-r2-break-8 | spec Gates | (= F13) a review can run past the 1000 s hook limit and be killed half-written |
| c1-r2-break-9 | spec Break-check answer | change findings block at Major even when `pass_blocking` is Blocker: later rounds judge stricter than round 1 |
| c1-r2-break-10 | spec Carried items | no status or blocking rule for carried items; blocking contradicts "never shown to reviewers" |
| c1-r2-break-11 | spec Settings | the largest row is already 3×3 = `max_runs`; any allowed tightening makes `check` refuse the kind |
| c1-r2-break-12 | spec run folder | run folder names have no project or random part: two worktrees collide in tmp |
| c1-r2-break-13 | spec break checker | the run folder gives the break checker the whole work; findings far from a change have no rule |
| c1-r2-break-14 | spec Rulings | in the cap round the reason is `round_cap`, so the person cannot `answer` a cause; with no proposal the entry fails its own check |
| Nit | design | "at most `max_runs` processes" but the fixer and cause finder also run in the round |
| Nit | design Names | the `plugin` gate is not defined |

## Trend

Round 1: 43 blocking. Round 2: 9 still open + 14 new = 23 blocking (c1-r2-break-1 and -8 repeat F2 and F13). The fixes grew design.md 241 → 348 lines and spec.md 183 → 370 lines; most new findings sit in the new text.
