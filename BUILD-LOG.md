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
