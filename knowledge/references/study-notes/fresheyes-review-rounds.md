---
type: Reference
title: "Study notes: the fresheyes design review, four rounds and two causes"
description: "Use when checking what the reviewing-work ideas cite about the fresheyes design review. A cleaned excerpt: the two causes found after four rounds (the pass bar did not fit a design; new work entered during the review), what changes, and the round tables of rounds 2, 3 and 4 (43 → 23 → 12 → 15 blocking), and the three cuts the author approved at the cap."
tags: [study-notes, reviewing-work, review-loop, case, fresheyes, pass-bar]
generated: { by: "claude-code/claude-opus-5-5", at: "2026-12-02T19:45:00Z" }
sources:
  - id: private-notes
    resource: the author's own review records for the fresheyes design (cycle 1, rounds 1 to 4), 2026-12-02 to 2026-12-03 (not published; this file is the excerpt)
    title: Author's review records for the fresheyes design
---

# Why the fresheyes design review ran four rounds: the two causes

Date: 2026-12-03. Copied from the author's review records: the causes, then the round tables of rounds 2, 3 and 4.
Only names and private file references were cleaned. "The author" is the person who owns fresheyes, a review plugin in
which fresh agent reviewers review a piece of work; round 1 found 43 blocking findings in its design.

What worked as the research said: one wide discovery, then only "is it fixed?" and "did the fix break anything?"; fresh fixers
and checkers; a cause finder on a twice-failed fix; the three-round cap handing the cycle to the person. Blocking findings fell
43 → 23 → 12, with no Blocker after round 1.

## Cause 1: the pass bar did not fit the kind of work

Round 1 defined Major as "a builder would build the wrong thing", and checkers applied it to every case the spec did not spell
out. A written design never passes that bar: each new paragraph gave 10 to 14 such findings (rounds 2, 3 and 4). The design
standard used for these documents (Ubl, "Design Docs at Google", as quoted in the author's document-review tool) asks for the approach, the key
decisions and their trade-offs, and calls the rest an "implementation manual". Cases left unwritten are found by the build's tests.
Knowledge page: pass-bar-first ("agree what 'done' means"). The rule broken: the bar was set, but not for this kind of work.

## Cause 2: new work entered during the review

At the cap the rule is to stop and let the person decide. Instead four new parts (60 lines) were added and checked by the break
checker; 13 of round 4's findings sat in them. New work is new surface and needs its own discovery (knowledge page
fixes-add-surface); a review in progress only checks fixes.

## What changes

* fresheyes: each kind carries its own definitions of Blocker, Major and Nit; for a design, a case left unwritten is a test for
  the build, not a Major. Work added during a cycle that is not a fix of a listed finding starts a new cycle.
* This cycle: closed by the author at the cap (2026-12-03). The findings real under the right bar are fixed; every edge case
  becomes a named test in the build phases.

## Round 2: is it fixed? did the fixes break anything?

Date: 2026-12-02. Pass bar unchanged: Blocker and Major block. Snapshot: `r2/` (design.md, spec.md, and the diffs against `r1/`).
Checkers: 6 fresh fix checkers (one per group of findings) and 2 fresh break checkers (design.diff, spec.diff), general-purpose, effort high.

### Fix checks: 34 of 43 fixed, 9 partly (a first failed repair each)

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

### Change findings (problems the fixes created): 0 Blocker, 14 Major, 2 Nit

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

### Trend

Round 1: 43 blocking. Round 2: 9 still open + 14 new = 23 blocking (c1-r2-break-1 and -8 repeat F2 and F13). The fixes grew design.md 241 → 348 lines and spec.md 183 → 370 lines; most new findings sit in the new text.

## Round 3 (the round cap)

Date: 2026-12-02. Snapshot `r3/` with diffs against `r2/`. Fixer for round 2 kept both files under their line counts (design 348 → 345, spec 370 → 367).

### Fix checks: 20 of 23 fixed, 3 partly (second failed repair each → cause finder)

| Id | Still failing |
|---|---|
| F2 / c1-r2-break-1 (same problem) | the late-Blocker hold is only in "end of a checking round"; round 1 of a cycle after a pass ("others are late finds") still goes `finding` → `passed` with a late Blocker unruled |
| c1-r2-break-14 | `answer` with `Proposal: none`: no source for the required `Assumption` and `Checked` fields |

### Change findings of round 3: 0 Blocker, 10 Major (after merging the two break checkers), 2 Nit

| Id | Problem |
|---|---|
| c1-r3-break-1 | (= F2) round 1 after a pass passes with a late Blocker; design says it cannot (both checkers) |
| c1-r3-break-2 | their_words are now the last prompts typed in the whole project by any session; other chats and agent-run `claude -p` prompts mix in; the author can plant a request; a nested `claude -p "fresheyes rule …"` records a ruling (both checkers) |
| c1-r3-break-3 | carried late finds now block in the next cycle (spec) while design says late finds are "not blocking" |
| c1-r3-break-4 | an overruled late Blocker "stays a late find", so it is carried and blocks again every cycle |
| c1-r3-break-5 | a rewrite "carries the open findings", but only those whose quote survives, which a rewrite removes: the Risks mitigation is mostly false |
| c1-r3-break-6 | a refused fixer write-back has no state (exit 2 = error); the assumption "the work changes only through the fixes" overclaims (both checkers; spec called it Nit) |
| c1-r3-break-7 | `review_deadline_s` 900 cannot hold a legal large round (9 × 300 s in 3 waves, plus fixer, retries, cause finder); a kill after the fixer's write-back leaves the round discarded but the work changed |
| c1-r3-break-8 | two kinds matching one file is an error; truescribe's `docs/design/**` and `**/requirements*.md` collide, and exit 2 is silent to truescribe's hook |
| c1-r3-break-9 | the break checker sees only `changes.md`; its answer's file and line coordinates are undefined |
| c1-r3-break-10 | phase 6 rows: one truescribe perspective "in place of `ears` and `whole-list`" names it twice |
| Nit | the Bash lock on `.claude/fresheyes` also matches the project settings layer |
| Nit | with `pass_blocking` Blocker, a Major on a changed line is neither a change finding nor a late find |

### Trend

| Round | Blocking |
|---|---|
| 1 | 43 |
| 2 | 23 (9 partly + 14 new) |
| 3 | 12 (2 partly + 10 new) |

Round 3 is the cap: the cycle goes to the person, with a cause finder's proposal for the repeated items.

## Round 4 (the extra round the author granted at the cap)

Date: 2026-12-02. Checks the three cuts (r4-fixes.md) and the author's four additions (fixer size budget, plugboard hub switches, how others use it, automatic review). Snapshot `r4/`, diffs against `r3/`.

### Fix checks: 10 of 12 fixed, 2 partly

| Id | Still failing |
|---|---|
| c1-r3-break-6 | a write-back refused because another run-folder file changed has no stated next state |
| c1-r3-break-7 | a hook killed after the fixer's write-back: the round is discarded but the target already changed |

### Change findings of round 4 (both break checkers merged): 0 Blocker, 13 Major, 3 Nit

| Id | Problem |
|---|---|
| c1-r4-break-1 | automatic review: whether the hook's recorded targets are cleared after a review is unsaid; kept → wakes the writer every stop (endless while waiting for the person); cleared → after `decide` nothing restarts the fix round (stalls) (both checkers; borderline Blocker) |
| c1-r4-break-2 | the hub notice fires only when `review` runs as a Bash call; the default background path never notifies the person |
| c1-r4-break-3 | every userConfig field holds a default and sits above registered plugins' layers, so it silently resets what a plugin set (both checkers) |
| c1-r4-break-4 | the `parallel` hub switch does nothing for hook-started reviews (forced to `max_runs`) |
| c1-r4-break-5 | the automatic path passes no `--request`; work without a request section gets intent "not judged" by default (A8) |
| c1-r4-break-6 | a late Blocker in a cycle that passes is never acted on: later cycles review only changed lines, a pass wakes nobody |
| c1-r4-break-7 | the fixer budget: a fix needing more room fails every rerun, reaches the person as `reviewers_failed` with only `retry`/`close`; 10% rounded down gives 0–4 lines on small work (both checkers) |
| c1-r4-break-8 | the userConfig fallback copies values into `~/.claude/fresheyes/`, the user's own layer, with no file named |
| c1-r4-break-9 | Gates still says "`on_request`: only the author's `review`", contradicting automatic review |
| c1-r4-break-10 | with `fixer: author`, the cause proposal has no field in the command output; design and spec disagree |
| c1-r4-break-11 | the cause-finder step prompt still asks for a route the cut removed from its schema |
| c1-r4-break-12 | the Bash lock now matches `.fresheyes/` with the slash, so `rm -rf .fresheyes` is not denied |
| Nits | phase 3 test wording after a passed cycle; "no other code" for the hub; scope table and G3 slightly inexact |

### Trend

| Round | Blocking | Where the new ones sat |
|---|---|---|
| 1 | 43 | whole design |
| 2 | 23 (9 partly + 14 new) | text the round-1 fixes added |
| 3 | 12 (2 partly + 10 new) | text the round-2 fixes added |
| 4 | 15 (2 partly + 13 new) | mostly the four additions (60 new lines) |

Every Blocker and Major of rounds 1–3 is fixed except two small partly items. New findings keep appearing only in newly written text, at about 10–14 per round.

## Round 4 fixes: the three cuts approved at the cap

Date: 2026-12-03 · Fixer: a fresh session, no history of the writing. Items: the round 3 tables above.
Changes approved by the author at the cap ("See, I accept to what you told"):
1 = late finds only noted, nothing carried between cycles, author-written cause entries cut (the cause finder stays);
2 = the request is an explicit input to `review`, prompt capture cut, locks described as accident guards;
3 = truescribe's move leaves this spec (phase 6 and `review_deadline_s` cut).
Line counts: design.md 345 → 340, spec.md 367 → 345.

