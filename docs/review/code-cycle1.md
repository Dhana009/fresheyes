# fresheyes v0.1: code review, cycle 1 (the one list)

Date: 2026-12-03. One wide round: 3 fresh reviewers (the loop and its states; isolation, lock and safety; tests against the
spec's phase tests), plus the lead's live test with the real `claude`. Pass bar: Blocker = the loop cannot end, data is lost,
or a reviewer can see the author's files or chat; Major = contradicts a quoted spec sentence, or a spec rule whose breaking
goes unnoticed (no test). 0 Blocker, 16 Major, 8 Nit (Nits do not block).

Live test (real claude 2.1.334): requirements.md with 5 flawed lines → round 1: 9 Major findings in 19 s; all marked fix →
fresh fixer + checks → passed in round 2 (61 s). Automatic review fired at turn end and woke the writer.

## Major (fix each, with a test named by its harm)

| Id | Where | Problem |
|---|---|---|
| K1 | hook_review.py:38, report chat line | the wake message and chat line tell the writer to run `fresheyes decide …`; `fresheyes` is not on the session's PATH, so the woken session could not record marks (live test). Use the full path from front-door.json (or ${CLAUDE_PLUGIN_ROOT}/bin/fresheyes) everywhere a command is shown |
| K2 | hook_review.py wake text | with `fixer` `fresh`, the woken writer edited the file itself, which counted as new work and started a new cycle (live test: cycle 1 ended `rewritten`). The wake message must say: do not edit the work; mark each finding fix or contest; the fresh fixer makes the fixes |
| K3 | controller.py:365, fixing.py:162 | `rewrite_share` never runs on the fresh fixer's write-back (left_hash set before _new_work); a fixer that replaces every line passes in round 2. Spec States, fixing row. No test mentions rewrite_share |
| K4 | controller.py:464 | after `uphold`, the author can contest the same finding again, for ever; spec Rulings: "the contest is lost" |
| K5 | hook_input.py:31, project.py | hooks take the root from CLAUDE_PROJECT_DIR, the CLI from the git top: a session started in a subfolder splits the state, the write lock guards the wrong folder, rulings are refused |
| K6 | selfcheck.py:118 | the "user hook" marker sits in the run folder's project settings, not a user-level hook; spec: "a marker printed by a user hook". Test a real user-level (or plugin) SessionStart hook marker, placed and removed safely |
| K7 | run.py:201 | the deny list is built from /tmp/fresheyes-runs at start; run folders made later (another review, another session) are readable. Spec: "everything the process may read and nothing else" |
| K8 | run.py:378 | a retried fixer starts from the half-edited copy of the failed try; restore the work's copy before each try |
| K9 | state.py:185 | an empty lock file reads as pid 0 and is taken; a stale lock can be taken twice. Use one atomic take |
| K10 | hook_bash_start.py:24 | writes to TMPDIR/fresheyes-bash-starts, a fourth place outside Files' closed list, never removed |
| K11 | tests/support.py:26 | no test runs the real `claude -p` (spec phase tests: "one end-to-end test runs the real claude -p"); add one, skipped unless FRESHEYES_LIVE=1, and run it once |
| K12 | tests/test_selfcheck.py:32 | the passing half uses a fake reply, so it passes with no deny rules; make the live test (K11) cover the self-check |
| K13 | cards.py:126 | `more_room` doubles only the spare lines; spec Rulings: "the fixer's `max_lines` doubles" |
| K14 | tests/test_rounds.py:128 | late-Blocker warning: only out['warnings'] checked, not that it leads the chat line and report |
| K15 | tests/test_layers.py:334 | the hub test only greps hub.ts; add the live hub check to the lead's live test list (no unit test can load plugboard) — fix: say so in BUILD-LOG and keep the grep test |
| K16 | tests/test_rounds.py:149 | no test has a late find in one cycle and then checks the next cycle |

## Nit (optional)

N1 failed_repairs recorded after reset (checking.py:130) · N2 `ended_by` `round_4` after extra_round (states.py:64) ·
N3 lock text match case-sensitive (hook_write_lock.py:44) · N4 `proposals` not masked in JSON output (controller.py:290) ·
N5 first over-budget try not asserted incomplete · N6 hook-round 1000 s test uses a stub · N7 noisy overlap: several
findings on one line from different items (live test line 15: 4 findings) — next version: "flag the class" · N8 kind glob
`**/requirements*.md` misses `signup-requirements.md` — document it in the README.
