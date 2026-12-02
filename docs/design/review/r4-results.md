# fresheyes review, cycle 1, round 4 (the extra round the owner granted at the cap)

Date: 2026-12-02. Checks the three cuts (r4-fixes.md) and the owner's four additions (r4-additions.md: fixer size budget, plugboard hub switches, how others use it, automatic review). Snapshot `r4/`, diffs against `r3/`.

## Fix checks: 10 of 12 fixed, 2 partly

| Id | Still failing |
|---|---|
| c1-r3-break-6 | a write-back refused because another run-folder file changed has no stated next state |
| c1-r3-break-7 | a hook killed after the fixer's write-back: the round is discarded but the target already changed |

## Change findings of round 4 (both break checkers merged): 0 Blocker, 13 Major, 3 Nit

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

## Trend

| Round | Blocking | Where the new ones sat |
|---|---|---|
| 1 | 43 | whole design |
| 2 | 23 (9 partly + 14 new) | text the round-1 fixes added |
| 3 | 12 (2 partly + 10 new) | text the round-2 fixes added |
| 4 | 15 (2 partly + 13 new) | mostly the four additions (60 new lines) |

Every Blocker and Major of rounds 1–3 is fixed except two small partly items. New findings keep appearing only in newly written text, at about 10–14 per round.
