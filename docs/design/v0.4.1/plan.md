# fresheyes v0.4.1: the person's switches, the agent's choices, "ask me first", add-kind

**Status: Released as v0.4.1 (2026-12-03)** · Owner: the owner · Last checked: 2026-12-03

Built on branch `build/v0.4.1` from `main` (v0.4.0). Each step is small, tested, and committed on its own.
Knowledge applied (Unfold): Front door (a small door: 4 switches), Label (values live in settings), Hyrum's Law (old
values keep working), A good test (through the front door, one behaviour each), Scale (the person's effort must not grow
with the number of files).

## Request

The owner, 2026-12-03, in their words:

1. "it should not be that automatic… It should be tell you you wrote this file… ask the user… It should not irritate
   you on day-to-day work".
2. "how do I add these new files to it?… it can ask me something like 'Let's configure that'".
3. "whatever the user needs, put this on the user-facing. Whatever the model can control, give that ability to the
   model, let the model decide"; "the other things they can control, but they don't need to show it on this page…
   they can override or change those things"; "you can use opus model with medium or high… most of the time for
   reviewing".
4. "they should be able to install it freely… it should work the same way for everybody… they are using cloud
   session".

## The design

### 1. Automatic review asks first

* `auto_review` takes `on`, `ask` or `off`; the default is `ask`. Old values keep working: `true` reads as `on`,
  `false` as `off` (Hyrum's Law).
* With `ask`: a written file of a known kind is queued as today (hook_queue). When the turn ends, the Stop hook does not
  review; it wakes the agent once with one line: "fresheyes: <file> was written. Ask the person in one line whether to
  review it now; on yes run <bin> review <file>; on no do nothing." and unqueues it. A later change to the file asks
  again; the same change never asks twice.
* `on` keeps v0.4.0's background review; `off` does nothing.

### 2. Adding a kind of review: `fresheyes add-kind`

* The `/fresheyes` command and the skill tell the agent: when the person wants a new kind of review, ask them one
  question at a time (which files, by a pattern such as `**/notes/*.md`; what to check, one question per line; how
  strict by default), then run the front door with the answers. The person never edits a file.
* `fresheyes add-kind --name N --paths GLOB [--paths GLOB…] --check "Q" [--check "Q"…] [--level L] [--project]` writes
  `kinds/N.json` and `perspectives/N.md` (items `N.1`, `N.2`… from the questions) in the user's fresheyes folder, or
  with `--project` in the project's `.claude/fresheyes/`. Each level uses `intent` plus `N`; strong adds `harm`.
  It then runs `fresheyes check` and, when the check fails, removes what it wrote and exits 2 with the reason. A
  name already taken is refused.

### 3. Settings: four for the person, choices for the agent, the rest in the file

* **The hub shows 4 switches** (plugin.json `userConfig`): `auto_review` (on, ask, off; default ask), `confirm_level`
  (agent, person: "confirm the level with me"; default agent), `max_model` (haiku, sonnet, opus; default opus),
  `max_effort` (low, medium, high; default high, never above high).
* **The agent chooses per review**, in its command: `--level` and `--why` (as today), `--check` (as today), `--fixer`
  (as today), and new `--model ROLE=MODEL` and `--effort ROLE=EFFORT` (ROLE: reviewers, fixer, fix_checker,
  break_checker, cause_finder; repeatable). A choice above `max_model` or `max_effort` is refused (exit 2, naming the
  limit), so the agent picks again within it. The choices are kept with the cycle, like `--level`.
* **New defaults:** discovery reviewers, fix checkers, break checker and cause finder run on opus at medium effort
  (light: low, strong: high, by the level's effort shift); the fixer on sonnet at medium. A default above the person's
  limits is lowered to the limit, and the output says so.
* **Everything else stays in the settings file**, not on the hub: every key keeps working in `~/.claude/fresheyes/
  settings.json` and the project's `.claude/fresheyes/settings.json`, and the README lists each key with what it does
  and its default. A value the person set on the hub before v0.4.1 for a removed field is still read from
  `userconfig.json`. A model or effort set in a settings file beats the new opus/medium default; the hub limits
  still cap it (lowered and said).
* **`confirm_level=person`** keeps today's behaviour: the agent proposes the level with its `--why`, the cycle waits
  (state `confirm_level`), and the person confirms or changes it by typing `fresheyes rule <id> cycle level <level>`;
  with `agent` the agent's level stands.

### 4. Same for everybody

* A fresh install in a clean profile from GitHub: `/plugin marketplace add Dhana009/fresheyes`, `/plugin install
  fresheyes@fresheyes`; the plugin loads and a light review runs.
* One run in a Claude Code cloud session (the web): install, then one light review. Any difference is fixed or written
  in the README. If this machine cannot start a cloud session, the owner runs the two commands there and reports.

**Trade-off:** opus costs more per review than sonnet; the owner chose quality for reviewing. **Alternative rejected:**
keep 32 switches on the hub; it lost because the person would have to understand internals to use it.

## Steps

| # | Step | Done means |
|---|---|---|
| 1 | Spec, README and decision record | spec Settings and front door, README settings table (every key), MADR `0003`, this plan |
| 2 | auto_review ask | tests: a written known file asks once, nothing runs; a second Stop does not ask again; a new change asks again; `on` reviews as before; `off` does nothing; `true`/`false` read as on/off |
| 3 | Agent choices and limits | tests: `--model reviewers=opus` is used by the reviewers; a choice above `max_model` or `max_effort` is refused with the limit named; defaults are opus/medium and sonnet/medium; a default above a limit is lowered and said |
| 4 | The 4 hub switches | plugin.json `userConfig` holds exactly the 4; HubTest updated; an older hub value of a removed field is still read; a settings-file key still works, and its model/effort beats the default but is capped by the hub limits |
| 5 | add-kind | tests: a kind is written and checked; `--project` writes to the project; a taken name is refused; a failing check removes the files; then a review of a matching file uses the new checklist |
| 6 | Command and skill text | `/fresheyes` and the skill say when to interview the person for add-kind and how to pass `--model`/`--effort`; with `confirm_level=person` they say the cycle waits for the person to type the level ruling, with `agent` that it does not (checked in the text) |
| 7 | Review | the code reviewed by fresheyes at medium; Blockers and Majors fixed |
| 8 | Proof | all tests pass; live: a clean-profile install loads and a light review runs; one cloud-session run (or the owner's report); the hub shows 4 switches after reload |
| 9 | Release | version 0.4.1, tag, push, install verified |
