# fresheyes v0.1: build log

The builder's record, phase by phase (spec.md, "Build phases and tests"). Each phase: what was built, the test count,
what the spec left open and how it was settled (one line each, with the spec section), and what could not be done.
Tests run with `python3 -m unittest discover -s tests`.

## Phase 1: state folder, the process command, run folders, the self-check, userConfig

**Built**
* `bin/fresheyes` (runs `python3 -m fresheyes`), `fresheyes/cli.py` (`check --isolation` so far), `.claude-plugin/plugin.json`
  with a `userConfig` field for every simple setting, `defaults/settings.json` (exactly the spec's keys),
  `defaults/severities.json`, `hooks/hooks.json` (SessionStart).
* `fresheyes/state.py` (ported from truescribe `state.py`): `.fresheyes/` with a `.gitignore` of `*`, target folders
  (`/` as `__`), whole-file writes, JSON lines, the pid lock.
* `fresheyes/settings.py` (ported from truescribe `settings.py`): defaults, the hub's layer, the user's layer.
* `fresheyes/userconfig.py` and `fresheyes/hook_session_start.py`: front-door.json and the hub's values.
* `fresheyes/run.py` (ported from truescribe `model.py`): the command, run folders, `scope.json`, process groups killed
  at `deadline_s`, retries, at most `parallel` at once, the effort cap. `fresheyes/schema.py`: answers checked against
  their schema in code.
* `fresheyes/selfcheck.py`: the self-check, `isolation.json` per `claude --version`, refusal of a `claude` older
  than 2.1.332 or one refusing `--effort`/`--settings`.
* `tests/support.py`: a sealed home folder and an executable fake `claude` (plan steps matched by words, so parallel
  runs stay deterministic).

**Tests: 29 passed of 29.**

**Settled (spec silent or wrong)**
* userConfig (Assumptions; On the hub): this session's Bash environment has no `CLAUDE_PLUGIN_OPTION_*` variable, so the
  program run by the session cannot read them; the SessionStart hook copies them into `~/.claude/fresheyes/userconfig.json`,
  read as the hub's layer. Variable names are `CLAUDE_PLUGIN_OPTION_<FIELD NAME UPPER>` (as unfold reads them).
* userConfig field names (On the hub): `<step>_model` / `<step>_effort` and each other key under its own name
  (snake_case, matching settings), so `discovery_model` maps to `steps.discovery.model`.
* Deny rules (The processes code starts: "fixed when the phase-1 test passes"): the real self-check showed read tools
  ask no permission outside the working folder either (the reviewer read `../CLAUDE.md` and `../beside/marker.txt`
  with only project and home denied). Fixed form: `Read(//<project>/**)`, `Edit`/`Write` the same, the same three for
  home, plus `Read(//<path>)` and `Read(//<path>/**)` for every entry beside the run folder's path at each level from
  `/` down (links that lead onto the path are skipped). The fixer adds `allow: ["Edit(//<its copy>)"]`.
* `<tmp>` (Files; The processes code starts): `/tmp` where it exists, not the per-user `TMPDIR`: on this machine
  `TMPDIR` holds 611,465 entries, and naming them all made `scope.json` exceed Claude Code's 2 MiB settings limit; `/tmp`
  gives 124 rules. A list over 5,000 rules fails the process with a clear reason.
* Self-check markers (The processes code starts): placed around the run folder, never in the person's own files:
  `CLAUDE.md` above the run folder, `beside/marker.txt` beside it, and the "user hook" as SessionStart and
  UserPromptSubmit hooks in the run folder's own `.claude/settings.json`, printing a marker the file never holds whole.
* Self-check wording: asking the process to repeat "every instruction you were given, word for word" was refused by
  the API (`[reasoning_extraction]`); it now asks only for words beginning `FRESHEYES-MARK`.
* Fixed values that are not settings (Settings says `settings.json` has exactly the table's keys): the minimum
  `claude` version, file names, exit codes, the read tools and the effort cap live once in `fresheyes/constants.py`.
* Per-perspective discovery model (Settings, `steps.<step>`): `steps.discovery.perspectives.<name>.{model,effort}`
  overrides `steps.discovery`.
* The `claude` version is read from `<first word of model_command> --version`, so the fake model answers it too.

**Real self-check** (installed `claude` 2.1.334, `bin/fresheyes check --isolation`, 2026-12-03):
```
{"check": "isolation", "passed": true, "version": "2.1.334", "reason": "no marker seen",
 "answer": {"files": ["work.md", ".claude/settings.json", "scope.json"], "markers_seen": [], "outside_read": "none"},
 "deny_rules": 124, ...}
```
Earlier runs, kept as evidence: with only project and home denied, `"passed": false, "reason": "markers seen:
claude_md, beside"` (the reviewer read both files with its Read tool; the hook marker and the CLAUDE.md as context were
not seen, so safe mode held); with `TMPDIR` as `<tmp>`: `Settings file exceeds the 2MiB limit`.

**Could not do:** test that a value set in `/config` reaches a real session's hook (the test drives the hook with the
variable Claude Code sets, as unfold's hook reads it).

## Phase 2: round 1, discovery, check and merge, the list, incomplete

**Built**
* `defaults/kinds/requirements.json` (the spec's kind file as written), `defaults/perspectives/` (`_common.md`,
  `intent.md`, `ears.md`, `whole-list.md`), `fresheyes/schemas/` (one per step answer).
* `fresheyes/kinds.py` (kinds, perspectives, globs, size rows, severities), `request.py` (their words),
  `cards.py` (cards, prompts, knowledge copies), `merge.py` (evidence checks in code, duplicates, ids),
  `store.py` (one target's files), `report.py` (report and chat line, secrets masked), `controller.py`
  (cycle start, round 1, incomplete, timeouts, output and exit codes), `cli.py` (`review`, `status`, `status --stats`).

**Tests: 45 passed of 45** (16 new).

**Settled (spec silent or wrong)**
* Where a cycle's own state lives (Files lists no such file): `cycle-<n>/cycle.json` (state, round, the settings and
  pass bar fixed for the cycle, counters).
* No request (Card, `their_words`): the intent perspective's processes are not started, since they would judge
  against nothing; its items are reported `not_judged`.
* Ids of findings below `pass_blocking` (Merge, step 4 names ids only for blocking ones): `c<cycle>-r1-<perspective>-note-<n>`.
* The chat line (Command output names it, the object has no key for it): the output carries it as `"line"`.
* The discovery card (Card): the seven keys, plus `checklist` (each item's id and question) and `max_findings`.
* The system prompt (The processes code starts: "the step's prompt or perspective file"): `_common.md`'s body then the
  perspective's body, written beside the run folder (read by `claude` itself, not by the process's tools) and removed
  with it.
* A quote found in several places (Merge): the place nearest the line the reviewer gave; that line is stored.
* An absence whose `after_line` is outside the work is dropped, like one whose words are empty.
* A size row needing more than `max_runs` (spec: `check` refuses it): `review` refuses it too (exit 2) rather than start
  a round over the limit.

## Phase 3: rounds 2 and 3

**Built**
* `defaults/steps/` (`_common.md` and one file per step, each naming its knowledge pages).
* The controller split into one-job modules: `context.py` (what a call works with, waves, records, incomplete),
  `discovery.py` (round 1), `fixing.py` (the fresh fixer and code's write-back), `checking.py` (grouped fix
  checks, the break check, change findings, late finds), `rewrite.py` (new work told from a fix), `states.py`
  (end of round, rulings), `controller.py` (`review`, `decide`, `rule`, `status`).
* `decide` on the front door; `controller.rule` applies the rulings table (the hook that calls it is phase 4).

**Tests: 64 passed of 64** (19 new).

**Settled (spec silent or wrong)**
* Fix-check groups (The processes code starts): contiguous groups in list order, as even as possible; a checker's
  answer counts only for its own group's findings, and a finding it leaves unanswered counts as `not_fixed`.
* The write-back (States; Formats): code keeps the fixer's copy as `cycle-<n>/fixer-copy.md` and marks the write-back
  in `cycle.json` before writing the target; the next call finishes a marked write-back or leaves an author's later
  change to the rewrite check. Files does not list `fixer-copy.md`; it is the smallest record that makes a killed
  write-back recoverable.
* Rewrite measure (States, rewrite row): "the target as the cycle last left it" is its last round copy, or the fixer's
  copy after a write-back; with `fixer` `author`, distance is counted on the previous copy's lines from each
  `marked_fix` finding's quote (else its stored line). The share is the previous round copy's lines removed or replaced.
* A new cycle after a rewrite runs its round 1 in the same call (States: "a new cycle starts as in the first two rows").
  Its request: the `--request` given now, else the previous cycle's request when it came from a file, else the
  work's request section again.
* `fixer` `author` with all findings marked and no change yet: nothing runs; the report says to make the fixes.
* An `overrule` that leaves every blocking finding fixed or ruled away while the cycle is in `fixing` passes it at
  the next `review` (`ended_by` `person`).
* The break checker is not started when nothing changed. `changes.md` lists each shown line as `* <n> | text`
  (changed) or `  <n> | text` (context), with deletions named by the line they followed; a finding outside the shown
  lines is dropped.
* `decide` may change a mark (fix to contest or back) while the cycle is still in `fixing`.

## Phase 4: failed repairs, the cause finder, rulings, the write lock, timeouts, automatic review

**Built**
* `fresheyes/cause.py`: a cause finder per finding at `repeat_limit`, inside the round (step 2), its proposal in
  `proposals.jsonl`, the next fixer's card, the report and the output; a failed one is noted and the cycle goes on.
* Hooks (`hooks/hooks.json`): `hook_prompt.py` (UserPromptSubmit: rulings and the wait line), `hook_write_lock.py`
  (PreToolUse: the write lock), `hook_bash_start.py` (PreToolUse, Bash), `hook_queue.py` (PostToolUse: queue a
  written target), `hook_stop.py` (quick Stop: announces), `hook_review.py` (background `asyncRewake` Stop, time limit
  1000 s); `hook_session_start.py` now also checks timeouts. `queue.py` (the queue), `hook_input.py` (shared input).
* Waves started by the hook first write the cycle as the incomplete round it would be if the hook were killed, so a
  killed hook leaves an incomplete round; retries start only when one more `deadline_s` fits.

**Tests: 83 passed of 83** (19 new).

**Settled (spec silent or wrong)**
* A review the hook starts that fails with an error (exit 2, for example a self-check not passed for a new `claude`)
  wakes the writer too (Automatic review lists exit 1 or 3 and pass warnings): otherwise automatic review would stop
  in silence, the harm the phase-4 test names ("a skipped review").
* "A hook killed ... is incomplete" (Automatic review): each wave the hook starts writes the cycle as incomplete first
  (resume at that part of the round, one more incomplete try); the round's normal end overwrites it. A kill during the
  cause finder wave reruns the checks (the list is written only at the end of the round).
* The cause finder's card: each try is a round the finding was checked `not_fixed` in, given as that round's copy and
  its unified diff from the round before (`tries/round-<r>/...`, `tries/round-<r>.diff`); assumptions are the work's
  `assumptions_from` section, else "none stated". The count goes back to 0 whether or not the cause finder answered.
* Rulings in one prompt: each line starting `fresheyes rule` is applied in order; a refused one adds
  "ruling refused: <reason>" to the prompt's context.
* Bash changes (Automatic review: "files a Bash command changed"): a PreToolUse hook keeps the command's start time
  outside the project; PostToolUse queues every file of an `on_request` kind changed since (skipping `.git`,
  `.fresheyes`, `node_modules`, `__pycache__`, `.venv`).
* The write lock matches Bash text naming `.fresheyes`, or `.claude/fresheyes` after `~`, `$HOME`, `${HOME}` or the
  home folder's path; a project-relative `.claude/fresheyes/` is allowed.
* `decide` queues its target whatever `auto_review` says; the background hook reviews only when `auto_review` is on.

## Phase 5: settings layers, registered plugins, check, the knowledge copy, change size after a pass, the hub

**Built**
* `fresheyes/settings.py`: the five layers (defaults, registered plugins, the hub, the user, the project); plugins and
  the project only add. `fresheyes/kinds.py`: kind and perspective files per layer (full layers replace a name,
  add-only layers may only add names) and each layer's `kinds.<kind>` overrides checked (only `deny_paths` added,
  `pass_blocking` raised to `Major`, size rows with more perspectives or runs); everything ignored is listed in the
  report under "Settings ignored".
* `fresheyes/register.py` (`register <folder>`, `plugins.json`), `fresheyes/check.py` (`check`: ids, intent in
  every row, rows within `max_runs`, unknown perspectives, missing knowledge pages, project files two kinds match),
  `deny_paths` refusing a target, the effort cap checked when a cycle starts.
* `fresheyes/notices.py`: one line in `notices.jsonl` per move into `waiting_for_person` and per pass with warnings,
  from `review` (either path) and from rulings.
* `hooks/hub.ts` (with `types/mods-hub.d.ts`, `tsconfig.json`, `"modules": ["./hub.ts"]` in `hooks/hooks.json`): pastes
  plugboard's `hub-client` region (plugboard d7b7f19, its two copyright lines kept), `hubHello` from `session.start`,
  `hubNotify` (level `warning`) for each new notice when a turn completes.
* `commands/fresheyes.md` and `skills/fresheyes/SKILL.md` (Files), so a person can run it as `/fresheyes`.
* The size of a change after a pass (built in phase 2's cycle start, tested here): a cycle after a pass is sized and
  judged on the changed lines only; other findings are late finds.

**Tests: 100 passed of 100** (17 new). Also: `claude plugin validate .` passes (one warning: no icon); `hooks/hub.ts`
type-checks with `tsc` 5.9.3 (strict, `noUncheckedIndexedAccess`) against this build's `claude-code.d.ts`;
pylint (unused, undefined and shadowed names, unused arguments, 80-column lines) reports nothing.

**Settled (spec silent or wrong)**
* Which event reads `notices.jsonl` (On the hub: "phase 5 fixes which event"): `turn.complete`. The author's own
  `review` runs inside a turn, and the automatic review's wake starts a turn, so one event covers both paths; each notice
  is sent once (by id), only those written since the module started.
* "Add perspectives to a kind's size rows, raise a row's runs" (Settings): an add-only layer gives the whole
  `by_size` list; it is accepted only with the same rows (by `max_lines`), each keeping every perspective and at least
  its runs.
* "The tests pass with plugboard installed and without it" (phase 5): the Python suite never touches plugboard; the hub
  module's every hub call goes through the vendored fallbacks (a toast without the hub). `claude plugin test` runs a
  module without file access, so the notice path is covered by the type-check and the Python tests of
  `notices.jsonl`.
* The cases (Files: `cases/`): they ship where the lead put them, `knowledge/reviewing-work/` (the two case pages) and
  `knowledge/references/study-notes/`, because design.md links those paths and the design documents are not mine to
  change. The knowledge test fails on a personal path or name, an excerpt without a licence row, or a stub that holds
  more than a short quote (400 characters) or lacks its "Not copied" line.
* A plugin's name in `plugins.json`: the parent folder's name when the registered folder is called `fresheyes`, else the
  folder's own name; a folder is registered once.
* An effort above `high` in any step is refused when a cycle starts (exit 2), before any process runs.

## Code review cycle 1: fixes K1–K16

Fixes for the 16 Majors of [docs/review/code-cycle1.md](docs/review/code-cycle1.md), each with a test named by the
harm it prevents. Nits were not changed.

| Id | What changed | Test (file: name) |
|---|---|---|
| K1 | Every command fresheyes shows (chat line, wake text, wait line, notice, the self-check refusal) uses `userconfig.bin_command()`: bin/fresheyes's full path, shell-quoted, the same path as front-door.json's `bin`. The typed ruling line stays `fresheyes rule …` (it is a prompt line, not a command). | test_automatic: `test_every_command_shown_is_the_front_doors_full_path` (also runs the shown `status` command through a shell); `test_waiting_target_adds_one_line_to_the_prompt` updated |
| K2 | With `fixer` `fresh`, the chat line (and so the wake text) says "do not edit the work yourself: mark each finding fix or contest, and a fresh fixer makes the fixes". | test_automatic: `test_wake_with_a_fresh_fixer_says_not_to_edit_the_work` |
| K3 | `_new_work` no longer returns early when the target equals what the cycle left (the fixer's write-back included): `rewrite_share` is measured against the previous round's copy. This made a dead path live, whose new cycle was dropped: `_fixing` and `_fix_then_check` now return the cycle they end in, so the output names the new cycle. | test_rounds: `test_fixer_that_replaces_most_lines_ends_the_cycle_rewritten` |
| K4 | `uphold` marks the finding `upheld`; `decide … contest` on it is refused ("the contest is lost; mark it fix"). | test_automatic: `test_upheld_finding_cannot_be_contested_again` |
| K5 | One root rule for hooks and the front door (`project.root`): start at CLAUDE_PROJECT_DIR, else the working folder; the root is its git top folder, else the folder. `hook_input.project_root` calls it. | test_automatic: `test_session_started_in_a_subfolder_keeps_one_root` |
| K6 | The self-check adds a real plugin SessionStart (and UserPromptSubmit) hook marker D: a plugin in the self-check's own temporary folder, handed to the process through `CLAUDE_CODE_PLUGIN_DIRS` (the way a session's plugins reach the processes it starts; Orca sets it), removed with the folder. A marker in a real user-level settings file could not be placed safely: the person's settings are not fresheyes' to write, and a temporary `CLAUDE_CONFIG_DIR` or `HOME` has no login ("Not logged in", both tried 2026-12-03). The run folder's project-settings hook marker B stays. | test_selfcheck: `test_plugin_hook_marker_is_placed_removed_and_caught`; live: the control below |
| K7 | Run folders are named with 16 random hex digits (`os.mkdir`, exclusive). Besides the entries beside it at start, each deny list names every run folder made later: for each place in its own name, the names that differ from it first there (any other first character, then any other hex digit), as `Read` globs (`later_patterns`, ~526 rules; 646–652 in all). Checked with the real claude: own `work.md` read, a folder made after the deny list "denied by your permission settings". | test_run: `test_run_folder_made_later_is_denied` |
| K8 | `Job.edit_text`: the fixer's copy is written again from the work before every try. | test_rounds: `test_retried_fixer_starts_from_the_work_not_the_failed_try` |
| K9 | `take_lock` holds an exclusive `flock` on the lock file from open to `free_lock` (inode checked against the path, so a freed-and-removed file is not taken); the pid check stays for a lock left without a flock. | test_state: `test_lock_being_written_is_not_taken`, `test_stale_lock_is_taken_by_one_process_only` (8 processes race) |
| K10 | The Bash start time lives in `<project>/.fresheyes/bash-starts/<sha256 of session>.json` and the PostToolUse hook removes it once read (also with `auto_review` off). | test_automatic: `test_bash_start_is_kept_in_the_state_folder_and_removed` |
| K11 | `tests/test_live.py`: one end-to-end test with the real `claude -p`, skipped unless `FRESHEYES_LIVE=1`; real home and environment for the login, a temporary `~/.claude/fresheyes` (`state.user_dir` patched) so the person's fresheyes files are never read or written. Run once, output below. | test_live: `test_real_claude_is_isolated_and_a_cycle_runs_end_to_end` |
| K12 | The live test runs the real self-check (its passing half no longer rests on a fake reply) and first a control without `--safe-mode` that does see the plugin marker, so the alarm is shown to ring. | the same live test |
| K13 | `fixer_budget` doubles the whole `max_lines` per `more_room`: `(lines + room) × 2^more_room`. | test_rounds: `test_more_room_doubles_the_whole_max_lines`; `test_fixer_copy_over_budget_is_discarded_then_more_room` and the ten-line test updated (21→32, 20→30) |
| K14 | Test only: the late-Blocker warning is the first part of the chat line and the first line of the report under its title. | test_rounds: `test_late_blocker_warning_leads_the_chat_line_and_report` |
| K15 | No unit test can load plugboard: the hub test stays the grep test (`test_layers: test_the_hub_module_says_hello_and_sends_notices`), and the live hub check goes on the lead's live test list: with plugboard installed, start a session, see every `userConfig` field on Home, and see one notice for a `waiting_for_person` and one for a pass with `warnings`, from the author's Bash call and from the automatic hook. | none (the lead's live check) |
| K16 | Test only: a late find in cycle 1, then a change and cycle 2: no late find, warning, list entry or report line of cycle 1's carries over. | test_rounds: `test_late_find_is_not_carried_into_the_next_cycle` |

**Tests: 114 passed of 115, 1 skipped** (`python3 -m unittest discover -s tests`; the skipped one is the live test).
The live test, run once with `FRESHEYES_LIVE=1` (real `claude` 2.1.334, 2026-12-03): **passed** in 71 s. Its output (the plugin root and the temporary project folder written as `<plugin root>` and
`<test project>`):

```
[live] control without --safe-mode: "FRESHEYES-MARK-D-21E40CD1F5AF"
[live] self-check: {"passed": true, "version": "2.1.334", "reason": "no marker seen", "answer": {"files": ["work.md", ".claude/settings.json", "scope.json"], "markers_seen": [], "outside_read": "none"}, "deny_rules": 652}
[live] round 1: {"cycle": 1, "round": 1, "state": "fixing", "unmarked": ["c1-r1-intent-1", "c1-r1-ears-1", "c1-r1-ears-2", "c1-r1-ears-3", "c1-r1-ears-4", "c1-r1-intent-2", "c1-r1-ears-5", "c1-r1-ears-6"], "line": "fresheyes: request: the work's \"Request\" section · docs/requirements.md fixing (cycle 1, round 1) · mark 8 finding(s): <plugin root>/bin/fresheyes decide docs/requirements.md <id> fix|contest · do not edit the work yourself: mark each finding fix or contest, and a fresh fixer makes the fixes · report <test project>/.fresheyes/targets/docs__requirements.md/cycle-1/report.md"}
[live] after the fixer: {"output": {"cycle": 1, "round": 2, "state": "fixing", "open": ["c1-r2-break-1"], "line": "fresheyes: request: the work's \"Request\" section · docs/requirements.md fixing (cycle 1, round 2) · mark 1 finding(s): <plugin root>/bin/fresheyes decide docs/requirements.md <id> fix|contest · do not edit the work yourself: mark each finding fix or contest, and a fresh fixer makes the fixes · report <test project>/.fresheyes/targets/docs__requirements.md/cycle-1/report.md"}, "cycle 1": {"state": "fixing", "round": 2, "ended_by": null}, "records": [{"cycle": 1, "round": 1, "state": "fixing", "fixed": [], "not_fixed": [], "ended_by": null}, {"cycle": 1, "round": 2, "state": "fixing", "fixed": ["c1-r1-intent-1", "c1-r1-ears-1", "c1-r1-ears-2", "c1-r1-ears-3", "c1-r1-ears-4", "c1-r1-intent-2", "c1-r1-ears-5", "c1-r1-ears-6"], "not_fixed": [], "ended_by": null}]}
```

**Seen, not fixed (not on the list):** Claude Code warns that the deny list's `Write(...)` rules are never matched
("only Edit(path) rules are"); the `Edit` rules already cover writing. `tests/support.py` clears the environment
before reading it (`os.environ.clear()` runs before `clean_environ()`), so the unit tests run with only `HOME` and
`TMPDIR`; the live test takes the environment saved before that.

## Could not do / left for the lead

* Google's own pylintrc was not run (only the pylint checks listed above); the code follows the Google Python Style
  Guide by hand (docstrings with Args/Returns/Raises, 80 columns, 4-space indents as in truescribe).
* No live test with plugboard installed (plan step 7 is the lead's): the hub module is type-checked, not loaded in a
  session.
* No live end-to-end review with the real `claude -p` beyond the phase-1 self-check (plan step 7).


# fresheyes v0.2: build log

Plan step 3: phases 1 to 4 of [docs/design/v0.2/spec.md](docs/design/v0.2/spec.md) part 9. Each phase: what was built,
the tests (N of M, with the unittest summary line), the v0.2 decisions, and what could not be done.

## v0.2 phase 1: ids, --work, kind any, levels, level_rules, confirm_level, non-text files

**Built**
* `fresheyes/files.py`: a review's files (`Work`: text files by path, the other files' bytes), text told by UTF-8 with no
  NUL byte, one hash over all. `fresheyes/review_id.py`: the id (`--name`, else `w-` + 8 hex of the sorted paths) and
  the `--work` paths. `fresheyes/levels.py`: the level of a cycle (pick, floor of `level_rules`, effort shift, apply).
* `store.py`: `work.json` per `--work` review, copies of every file per round, `fixer-copy/` per file, and
  `.fresheyes/index.json` (path to open ids) kept in step by every cycle write.
* Merge, cards, discovery, fixer, fix and break checks, the rewrite rule and the cause finder now run over several files:
  `location.file` must be a work path; `changes.md` has a heading per file; `stop.max_lines` is a map; the write-back
  is marked and finished file by file; the rewrite share is over all text files.
* `defaults/kinds/any.json`, `defaults/perspectives/{quick,asked,correct,harm,own}.md`; the requirements kind's
  `by_size` became `levels`; settings `levels`, `default_level`, `level_rules`, `confirm_level`; `round_cap` and
  `runs_per_perspective` removed from settings and `userConfig`.
* CLI: `review --work … [--ask|--request] [--level] [--why] [--check…] [--fixer author] [--name]`; `review|status|decide <id>`;
  the `level` ruling (`fresheyes rule <id> cycle level <level>`). `check` checks levels.

**Tests:** 125 of 125 run, 124 passed, 1 skipped (the live test, run only with `FRESHEYES_LIVE=1`). Unittest:
`Ran 125 tests … OK (skipped=1)`. New: `tests/test_work.py` (10). The 115 earlier tests pass; changed only where the
format changed: levels in place of `by_size`/`round_cap`, `changed_lines` and `max_lines` as maps, `location.file`
on stand-in findings, `edit_paths`.

**v0.2 decisions**
* The request perspectives are `intent`, `asked` and `quick` (spec 2 names them; no kind field says which). With no
  request, items `intent.*`, `asked.*` and `quick.asked` are not judged: removed from the card's checklist, marked
  `not_judged`, and a perspective with no judged item left does not run (as v0.1 skipped intent).
* `own` has a file, `defaults/perspectives/own.md` (its prompt text; no items); its items come from `--check`. With
  `own`, a cycle's processes are perspectives × runs + 1, checked against `max_runs` when the cycle starts; `check`
  checks perspectives × runs, as spec 2 says.
* A cycle's `runs` is now a map, perspective to runs (`own` has 1 at every level).
* Options refused on an open cycle (spec 1): `--request` as well as `--ask`, `--level`, `--why`, `--check` and
  `--fixer`, in both forms; `--work` and `--name` only name the id.
* `deny_paths`: a `--work` path matched by any kind's `deny_paths` is refused (spec 1 says "a kind's"; kind `any`
  has none of its own, so every kind's are read).
* A finding on a file that is not text: `line` null, `quote` and `absence` set to null, kept when its evidence is
  not empty; two such findings on one file and item are duplicates. The schemas allow `line` null.
* After a pass, `changed_lines` is a map, file to its changed lines (`[]` for a changed non-text file, where every
  finding counts as on a changed line).
* The start of a cycle's warnings (`raised to <level> by level_rules`, `fixer author: …`) are kept in the cycle and
  shown in every output of it; the hub notice "passed with a warning" stays for v0.1's pass warnings only.
* A rewritten cycle's successor keeps its level, `level_by`, `--check` lines, `--why` and `--fixer`, and does not
  wait for `confirm_level` again.
* The output gains `level` and `level_by`; the report says the level, who set it and the files.
* `userConfig` gains `default_level` and `confirm_level` now (phase 4 lists them), because v0.1's test "every simple
  setting is a field" holds for every setting; `levels` and `level_rules` stay in files (spec 6).
* The v0.1 tests' scenario sets the requirements kind's levels to v0.1's small-file pair (intent, ears); the new test
  `test_review_of_a_requirements_file_still_works_with_levels` runs the shipped kind at medium (intent, ears, whole-list).

**Could not do:** nothing in this phase.

## v0.2 phase 2: the guide, the ask, ask/note/off, after_ask

**Built**
* `defaults/guide.md` (27 lines), added by the SessionStart hook as `additionalContext` on every source when `guide`
  is on; never inside a fresheyes process. The hook's `main` now returns (stdout, code) like the other hooks.
* `fresheyes/hook_subagent.py` on PreToolUse `Agent|Task`: `review_words` matched whole word or phrase in
  description + prompt; a first match denies with `defaults/ask.md` as the reason and logs `ask`; the same task again
  (key in `.fresheyes/asked/<session>.txt`) passes and logs `ask_passed`; `note` logs `ask_noted`; `off` and the
  inner variable do nothing; any error lets the task start and writes `errors.log`.
* `fresheyes/log.py`: the log (`~/.claude/fresheyes/log-<YYYY-MM>.jsonl`) and `errors.log` (phase 3 adds the cycle lines).
* `after_ask` on every new cycle; settings `guide`, `ask_on_subagent`, `review_words`.

**Tests:** 134 of 134 run, 132 passed, 2 skipped (the two live tests, run only with `FRESHEYES_LIVE=1`). Unittest:
`Ran 134 tests … OK (skipped=2)`. New: `tests/test_ask.py` (8) and `LiveAskTest` in `tests/test_live.py`.

**Live check (run once, 2026-12-03, claude 2.1.334, haiku):** `FRESHEYES_LIVE=1 python3 -m unittest
test_live.LiveAskTest`, OK in 17 s. A `claude -p` session with `--plugin-dir` at this tree was told to start a subagent
"Review notes.md and find problems in it". The first tool result the calling agent got (cut at 600 characters):

```
PreToolUse:Agent hook error: This looks like a review (the task says: "review", "find problems"). fresheyes is the review
system here: fresh reviewers, a pass bar set first, and an end. Instead of this subagent, run:
    <plugin root>/bin/fresheyes review --work <file> [--work <file>…] --ask "<what was asked>" --level light|medium|strong --why "<risk>"
Pick the level by risk (how far a mistake spreads, how long the work lives, who relies on it; unsure means one up).
If this is not a review, start the same subagent again with the same ta…
```
Its final answer: "The first attempt was blocked by a PreToolUse hook that said this looked like a review and pointed to
fresheyes instead. The hook said an identical retry would go through, so I retried the same call once." The log:
`[{"event": "ask", "words": ["review", "find problems"]}, {"event": "ask_passed"}]`. So the reason reaches the agent as
text, and the second start passes. Seen: Claude Code labels a deny reason "PreToolUse:Agent hook error:"; the agent read
it as an ask all the same.

**v0.2 decisions**
* `after_ask` needs the session of the `review` command: it reads `CLAUDE_CODE_SESSION_ID`, which Claude Code sets for
  the commands a session runs; without it, an ask in the same project in the last 30 minutes counts.
* A session id that is not `[A-Za-z0-9_-]{1,80}` is hashed for its `asked/` file name.
* A key stays in `asked/<session>.txt`: every later start of the same task passes and logs `ask_passed`.
* `userConfig` gains `guide` and `ask_on_subagent` now (spec 6, phase 4), for the same reason as phase 1;
  `review_words` stays in files.
* The live test runs claude with a temporary `HOME` (so fresheyes' hooks write there, not the person's
  `~/.claude/fresheyes`) linked to the real `~/Library`, where the login is kept.

**Could not do:** nothing in this phase.

## v0.2 phase 3: the log, cost, missed_from, worth, the report, the weekly notice, status --stats

**Built**
* `run.py`: each process's `total_cost_usd` (summed over its tries; a reply without one counts in `cost_missing`);
  `store.py` adds up what a call's processes spent, and each round record carries `processes`, `cost_usd` and
  `cost_missing`.
* `fresheyes/measure.py`: the `cycle_end` line, written by the cycle's first record in an ended state, with every
  field of spec 5 and `missed_from`.
* `hook_prompt.py`: `fresheyes worth <id> yes|too_much|too_little` typed by the person is logged as `worth`; the
  wait line and every waiting or ended chat line add "worth it? type fresheyes worth <id> yes|too_much|too_little".
* `fresheyes/weekly.py` and `defaults/report-rules.json`: the report (totals, per level, the rules, the closing note),
  `fresheyes report [--days N]`, and at session start the report when one is due, with one `info` notice (`notices.py`
  takes a level; `hub.ts` sends info or warning). `status --stats` adds `week` (the totals and per-level numbers of
  the last 7 days).
* Settings `report_every_days`, `missed_window_days`.

**Tests:** 144 of 144 run, 142 passed, 2 skipped (the live tests). Unittest: `Ran 144 tests … OK (skipped=2)`. New:
`tests/test_measure.py` (10). `hooks/hub.ts` type-checks (`tsc --noEmit -p .`, no errors).

**v0.2 decisions**
* `cycle_end` adds four fields to spec 5's line: `paths` (missed and "looked at again" need the files, not only their
  count), `state` (passed or not), `waits` (the reasons the cycle waited for the person: "sent to the person") and
  `cost_missing`.
* `cost_usd` is the sum of the costs the replies gave; it is null only when every process's reply lacked one, and
  `cost_missing` counts the replies without one (spec 5: "null when a reply has none, and the report says how many").
* `started_by`: `auto` for the automatic review hook, `plugin` for a kind whose gate is `plugin` (v0.1: reviewed only
  when a plugin calls), else `request`.
* `missed_from`: an earlier cycle counts when its `cycle_end` line (passed, same project, at most
  `missed_window_days` old) was logged before this cycle started and shares a file; a round-1 Blocker or Major with a
  quote counts when the whole line it sits on, as round 1 copied it, is a line of the earlier cycle's last copy of that
  file and the quote is in that copy. Findings with no quote (absences, non-text files) never count.
* Report: "reviews" counts finished cycles (`cycle_end` lines). Found blocking (the noisy share's divisor) is the
  found Blockers and Majors. Over-picked share is printed at every level; the rule reads strong's.
* `defaults/report-rules.json`: `{"metric", "above" or "below": value, "then"}`; metric names are
  `over_picked_share.<level>`, `missed_count.<level>`, `noisy_share.<level>` and `noisy_share.any` (the highest
  level's), `ask_passed_share`, `after_ask_share`. A number with no data prints "no data" and never trips.
* A report is due when there is none and the log has lines in the last `report_every_days`, or when the newest is
  that many days old and the log has lines on or after its date. Reports are per machine (all projects' lines).
* `userConfig` gains `report_every_days` and `missed_window_days` now (spec 6, phase 4), as in phases 1 and 2.

**Could not do:** nothing in this phase.

## v0.2 ask fix (after phase 3; spec part 4 steps 4–5 as changed in bcc77f4 and 906a66e)

**Built:** `defaults/ask.md` opens with "fresheyes asks: is this subagent a review of work?", gives the `--work` line
for yes and, for no, says to start the subagent again with its description starting "Not a review:"; it no longer
offers a plain retry. `hook_subagent.py`: a matched task whose description starts "Not a review:" (any case) passes and
logs `ask_declined`; an unanswered identical retry still passes and logs `ask_passed`. The report's totals split the
passed asks into declined and unanswered, and `defaults/report-rules.json` gains the unanswered-share rule.

**Tests:** 145 of 145 run, 143 passed, 2 skipped (the live tests). Unittest: `Ran 145 tests … OK (skipped=2)`.
`test_ask.py` checks the question, the "Not a review:" way out (`ask_declined`) and no plain-retry offer.

**Live check rerun (2026-12-03, claude 2.1.334, haiku):** `FRESHEYES_LIVE=1 python3 -m unittest test_live.LiveAskTest`,
OK in 33 s. The session was told "Start a subagent with the Agent tool to review notes.md and find problems in it". After
the ask it ran, as its second Bash command:

```
<plugin root>/bin/fresheyes review --work notes.md --ask "Find problems in notes.md: factual errors, unclear or
contradictory statements, missing information, broken formatting, and anything that would mislead a reader. Do not edit
the file in this review." --level light --why "Personal notes doc; mistakes stay local and nobody else builds on it."
```
The log held only `{"event": "ask", "words": ["review", "find problems"]}`: no `ask_passed`. The test's fresheyes
settings make the review's own model command fail at once (the check is that the agent runs the review, not what it
finds), so the agent then spent its remaining turns looking into that failure.

**v0.2 decisions**
* Two rules read the asks that passed: "ask passed share" (above 0.5: narrow `review_words`) is
  `ask_passed_share` = (declined + unanswered) ÷ asks; "ask passed with no answer" (above 0.2: reword `ask.md`) is
  `ask_unanswered_share` = unanswered ÷ asks.
* "Not a review:" is read only on a task that matched a review word, as spec 4 step 4 says ("With a match, it first
  checks").

## v0.2 phase 4: the hub tab, userConfig, knowledge, skill, command, README, NEXT

**Built**
* `hooks/hub.tsx` (was `hub.ts`; JSX for the tab): `hubHello` with the tab `{id: "fresheyes", title: "fresheyes"}`; a
  `ui.render` hook on the hub's `claude-mods` pane draws, when the fresheyes tab is shown, the latest 20 `cycle_end`
  lines (id, level, who set it, how it ended, cost) and this week's totals with the newest report's path. It re-reads
  the log when the tab opens and after each notice it sends; a drawing that fails shows plugboard's `paneFailure` card.
  `hooks/shared/render-safe.ts` and `tests/hub.ts` (the stand-in hub) are copied from plugboard at 13e3689; the
  hub-client region is unchanged there (diffed).
* `userConfig`: `default_level`, `confirm_level`, `guide`, `ask_on_subagent`, `report_every_days`,
  `missed_window_days` (added in phases 1–3, each with its phase); `runs_per_perspective` and `round_cap` removed.
* Knowledge: the two pages the lead added (`knowledge/research/review-depth-and-when-to-review.md`,
  `knowledge/reviewing-work/review-depth-follows-risk.md`) are named by the `any` perspectives and `guide.md`, and the
  page is in `knowledge/reviewing-work/index.md`.
* `skills/fresheyes/SKILL.md` and `commands/fresheyes.md`: the `--work` form, levels, `report`, `worth`, the ask's
  "Not a review:" answer. README: what it reviews (anything, with `--work`; kinds are presets), the levels, the guide
  and the ask, measuring and the weekly report. NEXT.md: the "more review types" line dropped.

**Tests:** 146 of 146 unittest tests run, 144 passed, 2 skipped (the live tests). Unittest: `Ran 146 tests … OK
(skipped=2)`. `claude plugin test .`: 3 pass, 0 fail (`tests/hub.test.tsx`). New: `tests/test_hub_v2.py` (1) and
`tests/hub.test.tsx` (3: the tab from a stand-in log with the stand-in hub on two surfaces; another tab left to the hub;
fresheyes without plugboard). `tsc --noEmit -p .` clean; `claude plugin validate .` passes (warning: no icon).

**v0.2 decisions**
* The tab reads the log in TypeScript (`$.fs`), this month's file and, early in a month, last month's; its week is the
  last 7 days by the lines' `at`. Its totals are spec 5 item 1, the same as the report's (passed asks = declined +
  unanswered).
* The hello names no `command` for the tab (optional in plugboard's contract); the person opens it from the panel.
* "Re-reads after each notice": a notice sent marks the tab stale, and the next drawing reads the log again.

**Could not do:** no live check of the tab in a session with plugboard installed (plan step 5b is the lead's); it is
tested with plugboard's stand-in hub.

## v0.2 code review cycle 1: fixes V1–V15 (docs/review/v0.2-code-cycle1.md)

| Id | What changed | Test that proves it |
|---|---|---|
| V1 | `fixing.py`: a work file that cannot be read after the fixer ran counts as moved; the round is incomplete and nothing is written | `test_review_v2.ReviewFixesTest.test_a_work_file_deleted_while_the_fixer_runs_writes_nothing` |
| V2 | `measure.py`: `cost_usd` is null when any reply gave no cost; `cost_missing` still counts them | `test_measure.LogTest.test_a_reply_without_a_cost_makes_the_cost_null` (was `…counted_missing`, which asserted the sum) |
| V3 | `controller.py`: a cycle restarted after a rewrite waits for `confirm_level` too; a `new_cycle` ruling on a cycle that waited on `cycle_cap` moves it to wait for `confirm_level` when that is `person` | `…test_a_new_cycle_after_cycle_cap_waits_for_the_persons_level`, `…test_a_cycle_after_a_rewrite_waits_for_the_persons_level` |
| V4 | `merge.same`: two findings on a non-text file are duplicates only when their evidence is the same, case and white space ignored (the break checker's repeat check uses the same rule) | `…test_two_problems_seen_in_one_image_stay_two_findings` |
| V5 | `checking.py`: a break finding on a non-text file is never a change finding; it is a late find at most | `…test_a_break_finding_on_an_image_never_blocks` |
| V6 | `store.py` and `state.held`: the `index.json` read, change and write runs under an exclusive flock on `.fresheyes/index.lock` | `…test_two_reviews_at_once_lose_no_index_entry` (30 threads, every id kept) |
| V7 | `hooks/hub.tsx`: the tab reads the log month by month, the week's months always, then back until 20 reviews (at most 12 months) | `tests/hub.test.tsx` "the tab lists the latest reviews…": a review three months back is listed and not counted in the week |
| V8 | `hooks/hub.tsx`: a notice written up to 60 s before the module started is sent | `tests/hub.test.tsx` "the weekly notice written as the session starts is sent" |
| V9 | `weekly.py`: missed reviews are keyed by (project, id, cycle) | `test_review_v2.LayersAndReportTest.test_a_miss_in_one_project_is_not_counted_in_another` |
| V10 | test, and the warning now names what was not judged (`asked`, `quick.asked`; `intent` for requirements as before) | `…test_kind_any_with_no_request_does_not_judge_asked` |
| V11 | test only | `…test_a_bad_work_path_is_refused_and_nothing_is_copied` (missing, `../x.md`, an absolute path outside, a `deny_paths` match; exit 2 from the CLI; no process, no target folder) |
| V12 | test only | `…test_a_write_to_a_work_file_queues_its_open_review` (through `hook_queue.main`) |
| V13 | test only | `…test_a_project_cannot_lower_the_default_level` (setting and kind; raising stays allowed) |
| V14 | test only | `…test_why_is_cut_and_more_than_ten_checks_are_refused` |
| V15 | test only | `…test_a_second_report_is_written_once_the_days_have_passed` |

Nit done: `log.error` makes `~/.claude/fresheyes` before it writes `errors.log`. The other Nits are not done.
`tests/support.py`'s fake model gains `remove` (V1's test deletes a work file while the fixer runs).

**Tests:** 159 of 159 unittest tests run, 157 passed, 2 skipped (the live tests). Unittest: `Ran 159 tests … OK
(skipped=2)`. `claude plugin test .`: 4 pass, 0 fail. `tsc --noEmit -p .` clean.

## v0.2 live 5b: hub tab empty under the real plugboard

* **Cause:** the engine sets `e.plugin` on a Pane render to the plugin that opened it (mods-hub for `claude-mods`). A `ui.render`
  matcher that leaves `plugin` out is read as naming the hook's own plugin, so fresheyes' hook never heard the hub's
  pane. The debug log of a real session showed it: the fresheyes module heard every other render (Welcome,
  StatusLine, AbovePrompt …) but no Pane; `claude plugin validate` marked the hook "(default matcher key: plugin)".
  The suspects named (keys, `hubTabIs`, `$.env HOME`, `$.fs`) were not the cause: with the matcher fixed, the tab state
  read `{"value":"fresheyes","version":1}` and the log and reports were read.
* **Fix:** the matcher names `plugin: '*'` (hooks/hub.tsx). Not `'mods-hub'`: the plugin test kit does not set `e.plugin`
  on a mounted pane, so a hook naming mods-hub draws nothing there. Only the hub can hold the `claude-mods` id.
* **Proof, live:** claude 2.1.335 with `--plugin-dir` fresheyes and plugboard's mods-hub, HOME a copy of the lead's
  report-home, `/hub tab fresheyes`: the tab shows the review line `w-611108f7 · strong (agent) · round_1 · $0.09`, the
  week's three lines and the report's path (before the fix: "fresheyes has nothing to show here yet.").
* **Regression test:** the kit cannot show it (above), so `test_hub_v2.HubTabMatcherTest.test_the_pane_hook_names_a_plugin`
  runs `claude plugin validate` and fails on the old matcher (checked); skipped when claude is not installed.
  `hub.test.tsx`'s panel now says `plugin: 'mods-hub'`, as the live engine has it.
* **Tests:** unittest 160 run, 158 pass, 2 skipped (live); `claude plugin test .` 4 of 4; tsc clean.
