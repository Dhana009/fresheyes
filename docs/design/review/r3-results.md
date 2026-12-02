# fresheyes review, cycle 1, round 3 (the round cap)

Date: 2026-12-02. Snapshot `r3/` with diffs against `r2/`. Fixer for round 2 kept both files under their line counts (design 348 → 345, spec 370 → 367).

## Fix checks: 20 of 23 fixed, 3 partly (second failed repair each → cause finder)

| Id | Still failing |
|---|---|
| F2 / c1-r2-break-1 (same problem) | the late-Blocker hold is only in "end of a checking round"; round 1 of a cycle after a pass ("others are late finds") still goes `finding` → `passed` with a late Blocker unruled |
| c1-r2-break-14 | `answer` with `Proposal: none`: no source for the required `Assumption` and `Checked` fields |

## Change findings of round 3: 0 Blocker, 10 Major (after merging the two break checkers), 2 Nit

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

## Trend

| Round | Blocking |
|---|---|
| 1 | 43 |
| 2 | 23 (9 partly + 14 new) |
| 3 | 12 (2 partly + 10 new) |

Round 3 is the cap: the cycle goes to the person, with a cause finder's proposal for the repeated items.
