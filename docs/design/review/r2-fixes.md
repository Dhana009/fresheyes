# fresheyes, cycle 1, round 2 fixes

Date: 2026-12-03 · Fixer: a fresh session, no history of the writing. Items: [r2-results.md](r2-results.md).
Counts (23 blocking items): 19 fix, 1 cut, 3 fix + cut (F13, F14, c1-r2-break-8), 0 contested; both Nits fixed.
Line counts: design.md 348 → 345, spec.md 370 → 367.
Cut: the `turn_end` gate (to Open questions), the hash chain, `kind_order`, per-session prompt files and the
project's model/effort override.

| Id | Action | Section changed | How |
|---|---|---|---|
| F2 | fix | spec States (end of round 1, 6), Rulings (`overrule`); design step 3 | A cycle with a late Blocker awaiting a ruling cannot pass: it goes to the person, who rules it in (`block`) or away (`overrule`); design says the same. |
| F13 | fix + cut | spec processes (kill rule), Settings (`review_deadline_s`), Gates; design "How many reviewers", Names, Open questions | `turn_end` gate cut to Open questions (v1 runs on request or when a plugin calls it); one `review` call is capped at `review_deadline_s` 900 (truescribe's `stop_time_budget_seconds`), then the round is `incomplete`. |
| F14 | fix + cut | spec Settings (layers, "only add", table) | `kind_order` cut: a file two kinds match is an error; project and plugin layers may no longer set `steps.<step>.model/.effort` (the user layer still can, A12). |
| F17 | fix | spec phase 6 | The three truescribe kinds get names, `paths` from truescribe's `folders` default, gate `plugin`, `pass_blocking` Major, one perspective per kind from its `spec.json` review points, and the requirements `by_size` rows. |
| F19 | fix | spec Card, front door (hook), Files; design "Fresh eyes" | Prompts are saved by the hook in `.fresheyes/prompts.jsonl` (inside the write lock), per project, so no session id is looked up; `CLAUDE_CODE_SESSION_ID` and `sessions/` gone. |
| F31 | fix | design Assumptions | Design now says the self-check tests a CLAUDE.md and a user hook, and that for plugins the docs are the only source, matching the spec. |
| F37 | fix | spec Settings (`secret_patterns`) | Default is now a literal list of five regexes. |
| F40 | fix | spec phases 4 and 5 | Tests added: `ask_person` or a failed cause finder waits for the person and `answer` writes the entry; `secret_patterns` masking. |
| F42 | fix | spec Cause-finder answer, Cause entry, Files | Proposals kept in `cycle-<n>/proposals.jsonl`, numbered by code; an entry names one there or `none`. |
| c1-r2-break-1 | fix | as F2 | Same change as F2. |
| c1-r2-break-2 | fix | spec processes (fixer write-back); design step 2, Assumptions | Code writes the fixer's copy back only if the target still equals the copy it started from; else nothing is written and `review` exits 2; phase 3 test added. |
| c1-r2-break-3 | fix | spec Card; design "Fresh eyes" | Ruling lines and prompts of three words or fewer ("ok", "go on") are left out of `their_words`. |
| c1-r2-break-4 | fix | spec phase 6; design "Moving truescribe" | The switch check that could not fail is replaced by its real rule: the default changes only on the owner's yes after reading the results. |
| c1-r2-break-5 | fix | design step 2, Risks | "does not reset the round count" removed: the new cycle starts at round 1 with open findings carried; `cycle_cap` is what persists. |
| c1-r2-break-6 | fix | spec Files (write lock), Settings (layers); design "What is locked" | The write lock covers `~/.claude/fresheyes/` too; registered plugin layers only add, so `register` cannot replace a kind; `sessions/` gone. |
| c1-r2-break-7 | cut | spec Round record, States, Settings, Files, phase 4; design "What is locked" | Hash chain cut (`prev_hash`, `record_edited`, its test): records are protected by the write lock alone, as the design already said it was the real guard. |
| c1-r2-break-8 | fix + cut | as F13 | Same change as F13. |
| c1-r2-break-9 | fix | spec Break-check answer; design step 3 | A change finding is one at or above `pass_blocking`, not a fixed Major. |
| c1-r2-break-10 | fix | spec Carried items | Carried items are `open`, block at their severity, are fixed and checked like any finding; only round 1's reviewers never see them (merge folds a duplicate in). |
| c1-r2-break-11 | fix | spec Settings ("only add") | Plugin and project layers may raise `max_runs` along with `runs`, so tightening no longer fails `check`. |
| c1-r2-break-12 | fix | spec run folder | Run folders are made by `tempfile.mkdtemp`, so two worktrees cannot collide. |
| c1-r2-break-13 | fix | spec run folder, Break-check answer | The break checker's folder holds only `changes.md` (changed and context lines with line numbers); code drops a finding located outside it. |
| c1-r2-break-14 | fix | spec Rulings (`answer`), Cause entry | `answer` is accepted with reason `round_cap` too; with no proposal the entry is written with `Proposal: none`, which the entry check accepts. |
| Nit (max_runs) | fix | spec Settings | `max_runs` counts reviewer processes; the fixer and cause finders are not counted. |
| Nit (plugin gate) | fix | design Names | "A gate" now defines `on_request` and `plugin`. |
