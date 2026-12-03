# fresheyes v0.3: the specification (changes to v0.2)

**Status: Proposed (2026-12-03)** · Owner: the owner · Last checked: 2026-12-03

The details a builder needs for [design.md](design.md), written as changes to the v0.2 spec
([../v0.2/spec.md](../v0.2/spec.md)). Everything not named here stays as v0.2 has it.

## 1. skill-creator comes with fresheyes

`.claude-plugin/plugin.json` adds:

```json
"dependencies": [{"name": "skill-creator", "marketplace": "claude-plugins-official"}]
```

`.claude-plugin/marketplace.json` adds at its root:

```json
"allowCrossMarketplaceDependenciesOn": ["claude-plugins-official"]
```

Claude Code installs and enables skill-creator with fresheyes, and refuses to load fresheyes when it is missing or
disabled, naming it. fresheyes adds no check of its own. The README's install section names the dependency.

## 2. The guide

`defaults/guide.md` gets one section after "During a review":

```
**After a review, fix the source too.** When the work was made by following a skill, a plugin, a character or a rule
file, each finding fixed in the work is that file's mistake as well, and it comes back unless that file changes. If
the finding is something every future piece of work of this kind should get right, the file is missing it: add it.
Treat a check the person gave as such a rule unless they said it was a one-off. When
the review ends, ask the person, and only after their yes fix that file and add the case to its tests as `evals/<case>/prompt.md`
with `graders/criteria.md` (the form `claude plugin eval` runs), then record it:
`{bin} learned <id> --source <file> --test <case folder>`. When nothing made it, record
`{bin} learned <id> --none --why "..."`.
```

## 3. The "Learn from it" step

**When.** A cycle ends as `passed` or `closed_unresolved` with at least one finding whose status is `fixed`, and the
setting `learn_step` is not `off`. Not for `rewritten`, not while `waiting_for_person`, not when nothing was fixed.

**State.** At that moment code sets, once, in `cycle.json`: `"learn": "waiting"`, and adds the id to
`.fresheyes/learn-waiting.json` (a list of `{"id", "cycle", "session"}`, written under the index lock). A cycle with
no fixed finding gets `"learn": null`.

**Session.** `start_cycle` stores the caller's session id in `cycle.json` as `"session"` (from `options["session"]`,
already passed in v0.2); `null` when the review was started by a hook.

**Output.** The command's JSON gets `"learn": {"fixed": [finding ids], "next": "<the text below>"}`; the chat line ends
with the same text; `report.md` gets a section `## Learn from it` with the fixed findings and the text:

```
Learn from it: <n> finding(s) were fixed in the work. If a skill, plugin, character or rule file made this work, it
is missing whatever every future piece of work of this kind should get right; treat a check the person gave as such a
rule unless they said it was a one-off. Ask the person first; only after their yes, fix that file and add the case
to its evals/, then: <bin> learned <id> --source <file> --test <case folder>. Otherwise:
<bin> learned <id> --none --why "...".
```

Live test 2026-12-03, first wording: the step was shown and answered in 2 of 2 runs, but both answered `--none`
("the check was the user's own, the skill never asked for it"); the sentence about the person's checks was added after. Second wording: 3 of 3 saw the skill was missing the rule, but
2 of 3 changed it (through the shell) without the person's yes, pushed by the reminder; "ask the person first" was
added after.

## 4. `fresheyes learned`

| Command | Does |
|---|---|
| `learned <id> --source PATH [--test PATH]` | records that the source was fixed |
| `learned <id> --none --why TEXT` | records that no skill or rule made the work |

* The id's latest cycle must have `"learn": "waiting"`; otherwise exit 2 with why (no ended cycle with fixes, or
  already answered).
* `--source` and `--test` are paths that must exist (file or folder; they may be outside the project, such as
  `~/.claude/skills/<name>`); stored as absolute paths. `--none` needs `--why` (at most 300 characters, masked by
  `secret_patterns`). `--source` and `--none` together, or neither, is exit 2.
* Code sets `"learn"` to `"source"` or `"none"`, with `learn_source`, `learn_test`, `learn_why`, removes the id from
  `learn-waiting.json`, and appends a log event:
  `{"event": "learned", "project", "id", "cycle", "answer": "source"|"none", "source", "test", "fixed": <n>}`.
* Prints `{"target", "cycle", "learn", "source", "test"}`, exit 0.

## 5. The reminder at turn end

`hook_stop.py`, before its auto-review line, reads `.fresheyes/learn-waiting.json` only (never every target) and
takes the entries whose `session` is the hook's `session_id` and that are not yet reminded.

* `learn_step: ask` (default): returns `{"decision": "block", "reason": "<the step's text for those ids>"}` once, so
  the agent reads it and answers; code marks those entries `"reminded": true` first, so a second Stop passes.
* `learn_step: note`: a `systemMessage` line to the person only, and marks them reminded.
* `learn_step: off`: nothing; the step text in part 3 is not printed either.

Entries with `session: null` are never reminded; the weekly report counts them as unanswered.

## 6. Setting

`defaults/settings.json` and `plugin.json`'s `userConfig` add `learn_step`: `"ask"` | `"note"` | `"off"`, default
`"ask"`, title "After a review, ask which skill made the work".

## 7. The weekly report

`weekly.measures` adds, over the window's `cycle_end` lines with `fixed` > 0 (matched to `learned` lines by project,
id and cycle):

* `source_fixed_share`: answered `source` / all such cycles.
* `learn_unanswered_share`: no `learned` line / all such cycles.

The report prints both under a heading "Learning from findings". `defaults/report-rules.json` adds:

```json
{"metric": "learn_unanswered_share", "above": 0.3, "then": "reword the learn step in guide.md and report.py"},
{"metric": "source_fixed_share", "below": 0.2, "then": "read the --none answers: is a skill being missed?"}
```

## 8. Tests

| Test | Guards against |
|---|---|
| plugin.json and marketplace.json hold the dependency and the allow line | skill-creator silently not installed |
| a cycle that passes with a fixed finding prints the step and sets `learn: waiting` | the step never shown |
| a cycle that passes with nothing fixed shows no step | asking about nothing |
| `learned --source` / `--none --why`: state, log line, removal from learn-waiting.json | answers lost |
| `learned` twice, on an open cycle, with a missing path, with neither or both forms: exit 2 | bad answers recorded |
| Stop hook blocks once for this session's waiting cycle and passes the second time | a stop loop |
| Stop hook ignores other sessions' entries and `learn_step: off` | reminding the wrong agent |
| weekly: both shares from a sample log; the two rule rows | the count wrong or missing |
| live (opt-in, like v0.2's): the practice-skill test in 3 fresh runs without the owner's CLAUDE.md line | the step not working on a real agent |
