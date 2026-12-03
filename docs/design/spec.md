# fresheyes: the specification

**Status: Draft (cycle 1)** · Owner: the owner · Last checked: 2026-12-02

The details a builder needs for [design.md](design.md): every format with one literal example, every setting, the
command line, the states, the front door, the files, the build phases and the tests. The reasons are in the design;
this file does not repeat them. A setting is defined only in the settings table here; a kind file's keys are defined
under Formats, and a setting `kinds.<kind>.<key>` overrides one of them.

fresheyes is Python 3 with the standard library only, in Google style, tested with unittest, as truescribe is (decision
0014, reported); `bin/fresheyes` runs `python3 -m fresheyes`. The modules that do the jobs of truescribe's `model.py`
(process group, kill, inner variable, reply parsing), `settings.py` and `state.py` are ported from them (copied, then
renamed), not rewritten, so the bugs they fixed stay fixed.

## The processes code starts

Every model step is one process, started by the controller with truescribe's command (reported, source outside this
project: truescribe `plugin/truescribe/model.py` and `defaults.json`) plus the scope, model and effort:

```
claude -p --output-format json                  (these four words: the setting model_command)
       --safe-mode --no-session-persistence
       --json-schema <the step's schema> --system-prompt-file <the step's prompt or perspective file>
       --tools Read,Grep,Glob --disallowedTools 'mcp__*' --max-turns <max_turns>
       --model <model> --effort <effort> --settings <run folder>/scope.json
```

`--effort` and `--settings` are not in truescribe's command; the self-check below tests that the installed `claude`
accepts both. The fixer's command differs in two places: `--tools Read,Grep,Glob,Edit`, and `scope.json` also allows
`Edit` on its copy of the target and nothing else. After it ends, code checks that no other file in its run folder
changed, that its copy is within the card's `max_lines`, and that the target still equals the copy the fixer started
from, then writes the copy back; if the target moved while the fixer ran, or the copy is over `max_lines`, the fixer's
copy is discarded and the round is `incomplete`. The fixer never touches the project.

**The run folder** is a new folder made by `tempfile.mkdtemp` under `<tmp>/fresheyes-runs/`, one per process. Code
copies into it everything the process may read and nothing else: the round copies of the work under its project-relative
path (the break checker gets only `changes.md`: each changed and context line with its line number in the work, and
its findings' `location` uses the work's own path and those line numbers), and
the knowledge pages its card names. It is the working folder; no `--add-dir` is given.
`scope.json` holds `permissions.deny` read rules for the project folder and the home folder: read tools ask no
permission inside the working folder, so an allow list alone would not bound them. Files a kind's `deny_paths` match
are never copied.

**The self-check** (`fresheyes check --isolation`) runs one process with the full command, with a marker in a CLAUDE.md,
a marker printed by a user hook, and a marker file in a folder beside the run folder; it passes when the process answers
in its schema and names none of the markers. The result is kept in `~/.claude/fresheyes/isolation.json` against
`claude --version`. `review` runs the self-check by itself the first time it meets a `claude` version and refuses
(exit 2) until it has passed for that version. The exact form of the deny rules is fixed when the phase-1 test passes.

The card goes on stdin. `FRESHEYES_INNER=1` is set, and every fresheyes hook exits at once when it sees it, as
truescribe's hooks do "in case safe mode changes" (truescribe decision 0005). The controller starts each process in its
own process group, kills the group at `deadline_s` and runs at most `parallel` processes at once.

| Step | Started when | Gets | Answers |
|---|---|---|---|
| discovery reviewer | round 1, `runs` times per perspective of the size row | the work, the perspective's checklist, the card | a verdict per item, findings with evidence |
| fixer | when `fixer` is `fresh`: on `review` once every blocking finding is marked and at least one is "fix", before the round's checks; one process | the card (its Touch only is the target's copy), the findings marked "fix" with any cause proposal for them, the work's copy | per finding `edited` or `not_edited`, what it changed |
| fix checker | each later round; the findings marked "fix" are split into at most `max_runs` − 1 groups, one process per group | each finding of its group, the previous round's copy and this round's copy | per finding `fixed` or `not_fixed`, evidence |
| break checker | each later round, once | the changed lines with `break_context_lines` lines around each change, the pass bar; not the list | findings, each with a line |
| cause finder | in the round where a finding's repair fails for the `repeat_limit`-th time | the finding, each try's copies and diffs, the work's assumptions, the `failed-repair-to-cause` page | the assumption, evidence |

A finding found fixed is final for the cycle and is not checked again. Round 1 never starts more than `max_runs`
processes: `fresheyes check` refuses a kind whose largest size row needs more. A process that times out, crashes or
answers outside its schema is retried `retries` times; then the round is `incomplete` (States).

## Formats

**Severities**, defined per kind: the defaults below live once in `defaults/severities.json`; a kind file's `severities`
(the same three keys) replaces them for that kind, and the card carries its kind's. The requirements kind keeps the defaults:
* `Blocker`: the work cannot be used for its purpose as written: it does the wrong thing, contradicts the request, or
  cannot be built or followed.
* `Major`: a checklist item fails in a way a reader or builder would act on wrongly or would have to guess.
* `Nit`: anything else (wording, style, polish). A Nit never blocks.

A design-type kind's `Major` leaves out cases the design does not write: such a case is a `Nit` worded as a test line,
"test (the harm it prevents)", for the build phases, and the builder settles it in code (design.md, step 0).

**Kind** `defaults/kinds/requirements.json`. Keys: `name`; `paths` (project-relative globs); `gate` (`on_request`: the
author runs `review`, and with `auto_review` on the Stop hook does too (Gates); `plugin`: the plugin that registered the
kind calls `review` itself); `assumptions_from` (the heading of the work's section that lists its assumptions, or null);
`request_from` (the heading of the work's own request section, or null; since v0.4 never the request, which is the
person's own messages (Card), and kept only so older kind files still load); `pass_blocking` (`Blocker` or `Major`);
`severities` (optional, Formats above); `by_size`:
```json
{"name":"requirements","paths":["**/requirements*.md"],"gate":"on_request","assumptions_from":"Assumptions",
 "request_from":"Request","pass_blocking":"Major",
 "by_size":[{"max_lines":40,"perspectives":["intent","ears"],"runs":1},
            {"max_lines":300,"perspectives":["intent","ears","whole-list"],"runs":2},
            {"max_lines":null,"perspectives":["intent","ears","whole-list"],"runs":3}]}
```
The first row whose `max_lines` is at least the size wins (`null`: no limit). The size is the work's line count in a
target's first cycle and after a cycle that did not pass; after a pass it is the number of lines changed since the
passed copy, and round 1 then reports findings only on changed lines (others are late finds). Every row includes
`intent`.

**Perspective** `defaults/perspectives/<name>.md`: front matter `name`, `version`, `knowledge` (the pages it rests on;
may be empty), then the checklist. The role, rules and report shape are shared and live once, in
`defaults/perspectives/_common.md`: a fresh reviewer for one perspective; judge only the listed items; quote the work for
every finding; grade by the severities on the card; at most `max_findings` findings, most severe first. Ids are stable and
never reused; `fresheyes check` refuses two items with one id.
```
- ears.shall: Does each line say "shall"?
- ears.one-thing: Does each line hold one response (one subject, one action)?
- ears.what-not-how: Does each line say what, not how?
- ears.testable: Can each line be tested, with its check under it?
- ears.no-vague: Is each line free of vague words?
- intent.need: Does the work do what their words ask for?
- intent.scope: Does it stay inside what was asked, adding nothing unasked?
- intent.non-goals: Does it avoid what their words rule out?
- whole-list.missing: Is any need in their words left without a requirement?
- whole-list.clashing: Do any two requirements contradict each other?
- whole-list.earns-place: Does every requirement trace to their words?
- whole-list.numbers: Does every number have a unit and say where it comes from?
```

**Step prompts** `defaults/steps/fixer.md`, `fix-checker.md`, `break-checker.md`, `cause-finder.md`: the shared role and
rules plus one job each: "fix only the listed findings, in the copy of the target, changing nothing else and staying within `stop.max_lines`"; "for each finding, answer fixed or not_fixed, quoting this round's copy; judge nothing else"; "find Blocker
or Major problems the changes created, against the pass-bar items, quoting the changed lines"; "name the one assumption
that makes these repairs fail, with evidence". **Schemas** `fresheyes/schemas/<step>.json`: one per answer below, matching its example.

**Card** (stdin; the five labels of the claude-way card, plus `pass_bar` and `knowledge`):
```json
{"goal":"Judge requirements.md against the ears checklist","done_means":"a verdict for every item ears.shall … ears.no-vague",
 "touch_only":["requirements.md"],"stop":{"deadline_s":300,"max_turns":20},
 "their_words":{"source":"request.md","text":"Write the requirements for saving a file…"},
 "pass_bar":{"blocking":"Major","items":["ears.shall","ears.one-thing","…"],"severities":{"Blocker":"…","Major":"…","Nit":"…"}},
 "knowledge":["knowledge/evidence-before-verdict.md"]}
```
Paths are relative to the run folder. The fixer's `stop` also holds `max_lines`: the round copy's line count plus the larger of
5 and that count × `fixer_growth` rounded up, doubled for each `more_room` ruling in the cycle. `their_words` is the request (v0.4, `docs/decisions/0002-request-from-the-persons-messages.md`): the
person's own messages in the caller's session, `{"source":"your messages in this chat","text":…,"window":{"anchored",
"messages","of"}}`; else the file named by `review --request` (runs with no chat); else `{"source":"none"}`, and the
request items are reported `not_judged` with the pass warning "… not judged: no request from the person". `--ask` and
the work's `request_from` section are never the request: `--ask` is kept as `author_ask` and shown in the report as
"the author's summary", never on a card. **Which messages** (`fresheyes/transcript.py`): only entries Claude Code marks as
the person's, origin `{"kind":"human"}`: `user` entries, and `attachment` entries of type `queued_command` with
`commandMode` `prompt` (a message sent while the agent was working). An entry with another origin (plugin, peer,
task-notification) or none (the summary a compacted chat starts with, "[Request interrupted by user]") never counts.
Also left out: tool results, `isMeta`, `isCompactSummary`, `isSidechain`, local command output, text Claude Code wraps
in tags (`<command-name>`, `<system-reminder>`, `<task-notification>`), `fresheyes rule`/`worth` lines and messages of
three words or fewer. Checked on a real 2,000-turn chat: 209 of the person's messages kept, none from anything else. The anchor is the first tool call whose input names a work path; the window
starts `request_before` messages before it and runs to now, keeping those and the newest when it holds more than
`request_messages`; with no anchor, the newest `request_messages_no_anchor`; each message is cut at `request_chars`.
**Finding the chat:** the Stop hook's `transcript_path`; for `review` run from a session's Bash, the record the
UserPromptSubmit hook keeps per session (Files), found by `CLAUDE_CODE_SESSION_ID`. their_words are read once when the
cycle starts, kept as `cycle-<n>/request.md` and shown first in the report (with how many messages and where the
window started) and the chat line.
**Request findings quote the person:** a perspective whose front matter says `quotes_request` (`true`, or a list of
item ids: intent, asked, `quick.asked`) gives each finding an `asked_quote`, the person's words copied from
their_words; code drops the finding when it is missing or not in their_words (white space read as one space, quote
marks and "…" splits allowed), and the report shows it beside the finding.

**Discovery answer:**
```json
{"items":[{"item":"ears.one-thing","verdict":"fail","findings":[{"severity":"Major",
  "location":{"file":"requirements.md","line":12},"quote":"shall store the file and show Saved","absence":null,
  "evidence":"two responses in one line"}]},{"item":"ears.shall","verdict":"pass","findings":[]}]}
```
An absence finding has `"quote":null` and `"absence":{"words":["Check:"],"after_line":7,"what":"no check under line 7"}`:
`words` is literal text that would be there if the missing thing existed. Code drops it when any of `words` appears
within `break_context_lines` lines of `after_line`, or when `words` is empty.

**Merge** (code, round 1):
1. Drop a finding whose item is not in the pass bar, whose quote (runs of white space read as one space) is not in the
   work, or whose absence fails the rule above.
2. Two findings are duplicates when they have the same item and one quote contains the other, or, for absences, the same
   item and `after_line`. The merged finding keeps the highest severity and that finding's evidence; `found_by` counts
   the runs.
3. An item's verdict is `fail` when any kept finding has it.
4. Findings at or above `pass_blocking` get ids `c<cycle>-r1-<perspective>-<n>`, numbered from 1 by severity, then line;
   the rest are `noted` and never block.

**Fixer answer:** `{"results":[{"finding":"c1-r1-ears-3","done":"edited","what":"split line 5 into two lines, each with its trigger"}]}`
(`done`: `edited` or `not_edited`; a `not_edited` finding still goes to its fix check, and counts as a failed repair if
not fixed).

**Fix-check answer:** `{"results":[{"finding":"c1-r1-ears-3","result":"not_fixed","evidence":"line 5 still has two responses"}]}`

**Break-check answer:**
`{"findings":[{"item":"ears.testable","severity":"Major","location":{"file":"requirements.md","line":14},"quote":"shall respond quickly","absence":null,"evidence":"no number to test"}]}`.
Code checks each like a discovery finding, drops a duplicate of an open finding, and drops one located outside
`changes.md`. On a changed line, a finding at or above `pass_blocking` is a **change finding** `c<cycle>-r<round>-break-<n>`
that joins the list as `open`; any other (a context line, or below `pass_blocking`) is a **late find**
`c<cycle>-r<round>-late-<n>`: one line in the report, never blocking, never carried.

**Cause-finder answer:**
`{"finding":"c1-r1-ears-5","proposal":"c1-cause-1","assumption":"…","evidence":"…"}`
(code numbers `proposal` per cycle and appends the answer to `proposals.jsonl`).

**The list** `<target folder>/cycle-<n>/list.json`: round 1's findings, then change findings, each with
`id`, `item`, `severity`, `quote` or `absence`, `location`, `evidence`, `found_by`, `status` and `failed_repairs`.
Nothing is carried from one cycle to the next.

**Round record** (one line of `reviews.jsonl` per round):
```json
{"cycle":1,"round":2,"settings_hash":"…","fixed":["c1-r1-ears-3"],"not_fixed":["c1-r1-ears-5"],
 "failed_repairs":{"c1-r1-ears-5":1},"change_findings":["c1-r2-break-1"],"late_finds":["c1-r2-late-1"],
 "state":"fixing","ended_by":null,"tokens":18400}
```
`ended_by` is set on a cycle's last record: `round_1`, `round_2`, `round_3`, `person`, `rewritten` or `timeout`.

**Decision** `{"finding":"c1-r1-ears-3","mark":"fix"}` · **Contest** `{"finding":"c1-r1-ears-4","mark":"contest","evidence":"…"}`
(evidence is required for a contest only).

**Ruling**, written only by the UserPromptSubmit hook from a line the person types,
`fresheyes rule <target> <finding id or "cycle"> <ruling> [text]`:
`{"target":"docs/requirements.md","on":"c1-r1-ears-4","ruling":"uphold","text":null,"session":"…"}` in `rulings.jsonl`.

**Command output** (one object): `{"target":"docs/requirements.md","cycle":1,"round":2,"state":"fixing",
"open":["c1-r1-ears-5"],"unmarked":[],"late_finds":1,"waiting_for":null,"warnings":[],"proposals":[],"report":"/abs/…/report.md"}`.
`warnings`, on a pass: a late find of Blocker severity, or intent `not_judged`; the chat line and the report start
with them. `proposals`: this round's cause-finder answers (with `fixer` `author`, the author's input for its next fix).
**front-door.json:** `{"bin":"/abs/plugin/bin/fresheyes","version":"0.1.0"}`. **plugins.json:**
`{"layers":[{"plugin":"example","folder":"/abs/example/fresheyes"}]}`.

## States

One state per cycle, and one status per finding.

**Finding status:** `open` → `marked_fix` or `contested` (the author's `decide`) · `marked_fix` → `fixed` (final), or
`open` with `failed_repairs` + 1 · at `repeat_limit` failed repairs a cause finder runs; the finding stays `open`, its
count back at 0 · `contested` → `open` (upheld) or `ruled_away` · a Nit is `noted` and
never blocks.

**Cycle states:**

| From | Event | To |
|---|---|---|
| (none) | `review`; fewer than `cycle_cap` of the target's last cycles in a row ended without `passed` | `finding` (round 1; pass bar and settings fixed for the cycle) |
| (none) | `review`; the last `cycle_cap` cycles in a row ended without `passed` | `waiting_for_person` (reason `cycle_cap`) |
| `finding` | round 1 done, no blocking finding | `passed` |
| `finding` | round 1 done, blocking findings | `fixing` |
| `finding` or `checking` | a process missing or malformed after `retries` | `incomplete`: the round's answers are discarded and the round number does not move |
| `incomplete` | `review` | the same round again |
| `incomplete` | the same round incomplete `incomplete_limit` times | `waiting_for_person` (reason `fixer_budget` when each try was a fixer copy over `max_lines`, else `reviewers_failed`) |
| `fixing` | `review` with an open blocking finding unmarked | `fixing`; nothing runs; the output lists `unmarked` |
| `fixing` or `incomplete` | `review` finds new work, checked before any other row: the target changed since the cycle last left it by anything but a fix (any change but the fixer's write-back; with `fixer` `author`, a changed line more than `break_context_lines` from every `marked_fix` finding), or more than `rewrite_share` of the previous round's copy changed | the cycle ends `rewritten`; a new cycle starts as in the first two rows (design.md, step 2) |
| `fixing` | `review`, all marked, at least one `marked_fix`, `fixer` is `fresh` | the fixer runs (a failure after `retries`, a copy over `max_lines`, or the target moved while it ran → `incomplete`, its copy discarded); code writes its copy back to the target; the rewrite row above and the next row then apply to that change |
| `fixing` | all marked, at least one `marked_fix`, and the fix made (by the fixer, or with `fixer` `author` by the author before `review`) | `checking` (round + 1) |
| `fixing` | `review`, all marked, every one `contested` | `waiting_for_person` (reason `contests`) |
| `checking` | the round's processes answered | the end-of-round order below |
| `waiting_for_person` | a ruling | the rulings table below |
| `waiting_for_person` | `person_timeout_days` pass | `closed_unresolved` |

In `waiting_for_person`, `review` runs nothing and prints what is waited for; a change to the work
is measured only when the cycle is back in `fixing`, so a rewrite cannot skip a wait. `passed`, `closed_unresolved` and
`rewritten` end the cycle; the next `review` of the changed target starts a new one. Timeouts are
checked by every `review` and `status` call and by the SessionStart hook; nothing runs in the background for them.

**End of a checking round,** in this order (the first of 1, 3, 4 or 5 that applies decides; 2 always runs):
1. Every blocking finding is `fixed` or `ruled_away` and none is `contested` → `passed`; late finds never hold it.
2. For each finding that has just reached `repeat_limit` failed repairs, a cause finder runs now, inside this round; its
   proposal goes on the next fixer's card and in the report (a failed cause finder is noted there), and the count is 0.
3. This round is the cap (`round_cap`, plus one if the person granted it) → `waiting_for_person` (reason `round_cap`),
   with the open findings, the contests and the cause proposals.
4. Only `contested` findings are left open → `waiting_for_person` (reason `contests`).
5. Otherwise → `fixing`.

With the defaults (`repeat_limit` 2, `round_cap` 3), a second failed repair can first happen in round 3, so step 2 runs
the cause finder and step 3 hands its proposal to the person: the cap wins, and the person sees the cause.

**Rulings** (typed by the person; the hook refuses one that does not fit the state or the finding):

| Ruling | On | Accepted when | Effect |
|---|---|---|---|
| `uphold` | a `contested` finding | the cycle is open | the finding is `open` again; the contest is lost |
| `overrule` | an `open` or `contested` finding | the cycle is open | the finding is `ruled_away` |
| `extra_round` | `cycle` | reason `round_cap`, once per cycle | the cap rises by one; failed-repair counts stay |
| `retry` | `cycle` | reason `reviewers_failed` | the round runs once more |
| `more_room` | `cycle` | reason `fixer_budget` | the fixer's `max_lines` doubles for this cycle; the round runs once more |
| `close` | `cycle` | any reason | `closed_unresolved` |
| `new_cycle` | `cycle` | reason `cycle_cap` | a new cycle at `finding`; the count of cycles without a pass restarts |

After each ruling, once nothing the reason named is still waiting, the cycle goes on: to `passed` if step 1 holds; else
it stays `waiting_for_person` while the cap is reached and no `extra_round` was given; else to `fixing`.

## Settings

Layers, lowest first: the plugin's `defaults/`; each registered plugin's folder, in the order of `plugins.json` (a
plugin registers with `fresheyes register <folder>` from its own SessionStart hook); the `userConfig` values, only those the person set (On the
hub); the user's `~/.claude/fresheyes/`; the project's `<project>/.claude/fresheyes/`. Each layer folder may hold
`settings.json`, `kinds/<kind>.json` and `perspectives/<name>.md`. The user layer's kind or perspective with the same
name replaces the earlier one; objects merge key by key, and the user layer's lists replace.

**Registered plugins and the project only add** (G5). They may add kinds and perspectives under new names, add
perspectives to a kind's size rows, raise a row's `runs` and `max_runs`, change `pass_blocking` from `Blocker` to
`Major`, and add to `deny_paths` and `secret_patterns`. Anything else they set is ignored and listed in the report. A
file two kinds' `paths` match is an error (exit 2), and `check` names both kinds.

Settings are read once, when a cycle starts, and kept with it (`settings_hash`); a change takes effect at the next cycle.

| Key | Meaning | Default |
|---|---|---|
| `model_command` | the command's first words; tests point it at a fake model | `["claude","-p","--output-format","json"]` |
| `kinds.<kind>.<key>` | overrides one key of a kind file; also `deny_paths`, files never copied into a run folder | the kind file; `deny_paths` empty |
| `steps.<step>.model`, `.effort` | per step: `discovery` (per perspective), `fixer`, `fix_checker`, `break_checker`, `cause_finder`; an effort above `high` is refused; capped by `max_model` and `max_effort` (Model and effort) | opus, medium; the fixer sonnet, medium |
| `max_model` | the most capable model any step may run on: `haiku`, `sonnet` or `opus` (On the hub) | `opus` |
| `max_effort` | the highest effort any step may run at: `low`, `medium` or `high` (On the hub) | `high` |
| `deadline_s`, `max_turns`, `retries` | per process | 300, 20, 1 |
| `max_runs` | most reviewer processes in one round (the fixer and cause finders are not counted) | 9 |
| `parallel` | processes running at once | 3 |
| `max_findings` | findings kept per process (its most severe; the report says when a process hit it) | 10 |
| `break_context_lines` | lines around each change that the break checker sees | 10 |
| `auto_review` | a changed target of an `on_request` kind when a turn ends: `on` reviews it in the background, `ask` has the agent ask the person first, `off` does nothing (Automatic review); `true` reads as `on`, `false` as `off` | `ask` |
| `fixer` | who makes the fixes marked "fix": `fresh` (a fixer process code starts) or `author` (the author's own session; the owner's opt-in, 2026-12-03) | `fresh` |
| `fixer_growth` | the most the fixer's copy may grow in one round, as a share of the round copy's lines (Card, `max_lines`) | 0.1 |
| `runs_per_perspective` | `by_size` (each kind's size rows) or `always_3` (3 runs in every size row, the owner's first loop decision) | `by_size` |
| `repeat_limit` | failed repairs of one finding before a cause finder runs | 2 |
| `round_cap` | rounds per cycle | 3 |
| `cycle_cap` | cycles in a row ending without a pass before the person is asked; only cycles that reached a checking round count, so a draft the author keeps editing before any fix restarts round 1 without counting | 2 |
| `incomplete_limit` | incomplete runs of one round before the person is asked | 2 |
| `rewrite_share` | share of the previous round's copy's lines removed or replaced (by a line diff) that makes a rewrite | 0.5 |
| `person_timeout_days` | waiting for the person before closing | 7 |
| `request_before` | the person's messages kept before the work's first touch (Card) | 12 |
| `request_messages` | most messages in a window with an anchor | 30 |
| `request_messages_no_anchor` | messages taken when the work was not touched in this chat | 12 |
| `request_chars` | the most characters kept of one message | 4000 |
| `request_short_words` | messages of this many words or fewer are left out ("ok", "go on") | 3 |
| `secret_patterns` | regular expressions masked in reports and the chat line | `["(?i)(api_?key\|secret\|token\|password)\s*[:=]\s*\S+", "sk-[A-Za-z0-9_-]{20,}", "gh[pousr]_[A-Za-z0-9]{36}", "AKIA[0-9A-Z]{16}", "-----BEGIN [A-Z ]*PRIVATE KEY-----"]` |

**Model and effort.** Each step's model and effort come from the settings (`steps`), unless the agent chose
them for this review with `--model ROLE=MODEL` or `--effort ROLE=EFFORT` (ROLE: `reviewers` for the discovery
step, `fixer`, `fix_checker`, `break_checker`, `cause_finder`; each repeatable); the choices are kept with the
cycle, like its level. The level's `effort_shift` moves a settings effort, never one the agent chose. Models rank
`haiku` < `sonnet` < `opus` by the family word a name holds, efforts `low` < `medium` < `high`. A choice above
`max_model` or `max_effort` is refused (exit 2, naming the limit), so the agent picks again within it; a settings
value above a limit is lowered to the limit and the output's `warnings` say so; a model name with no family word
cannot be ranked: as a choice it is refused, and from a settings file it is replaced by `max_model`, with a warning, so
the limit holds.

**On the hub (plugboard).** `.claude-plugin/plugin.json` declares exactly four `userConfig` fields, the switches a
person decides: `auto_review` (options `on`, `ask`, `off`; default `ask`), `confirm_level` (`agent`,
`person`; default `agent`), `max_model` (`haiku`, `sonnet`, `opus`; default `opus`) and `max_effort`
(`low`, `medium`, `high`; default `high`). Every other key is set in a settings file (Layers), and the README lists
each with its meaning and default. Only values the person set count: a field equal to its default is read as unset,
so the hub's layer never resets what a registered plugin set. A value set on the hub before v0.4.1 for a field
v0.4.1 removed (`<step>_model`, `<step>_effort`, and each other old field under its own name) is still read: it
stays in `userconfig.json` when the hook's variables no longer carry it, and it counts as the hub's layer, under the
user's and project's settings files. A hub value equal to its v0.4.0 default was no choice of the person's and reads
as unset, as v0.4.0 read it: an old hub `auto_review` `true` reads as unset (so `ask`), `false` as `off`; in a settings
file, `true` reads as `on`.
`hooks/hub.ts`, the mod part, pastes plugboard's `hub-client` region
(PLUG_IN.md; its copyright line kept), calls `hubHello` in `session.start`, and calls `hubNotify` (level `warning`,
the target, the reason or warning) once for each move into `waiting_for_person` and each pass with `warnings`, whichever
path ran `review`: the controller appends each to `~/.claude/fresheyes/notices.jsonl`, and phase 5 fixes which event
reads it (mods-hub's own Bash sensor, plugboard `mods/mods-hub/hooks/register.tsx`, reported, sees only Bash calls).

Never settable: the read-only tools, `--safe-mode`, the effort cap `high` (the owner's cap, decisions.md A12), where fresheyes writes
(Files), who may rule.

## The front door

`fresheyes <command>` prints one JSON object (Formats) and exits 0 (passed, or nothing to do), 1 (the author has work:
`fixing`, `incomplete`), 3 (with the person: `waiting_for_person`, `closed_unresolved`) or 2
(error). A SessionStart hook writes `~/.claude/fresheyes/front-door.json` so other plugins find it. The `/fresheyes`
command and the `fresheyes` skill call it (not `/review`: Claude Code has a built-in one). A target is one file, named by
its project-relative path; its folder is named by that path with `/` written as `__`.

| Command | Who | Does |
|---|---|---|
| `review <target> [--request FILE]` | author, the automatic review hook, or the plugin of a `plugin` kind | runs the next step of the cycle; the request is the person's messages in the caller's chat, else `--request` (Card); a new cycle also takes `--level`, `--why`, `--check`, `--fixer`, `--model ROLE=MODEL` and `--effort ROLE=EFFORT` (Model and effort) |
| `add-kind --name N --paths GLOB… --check Q… [--level L] [--project]` | the agent, after asking the person | adds a kind of review (Adding a kind) |
| `status <target>` | anyone | the state, the open findings and what is waited for |
| `status --stats` | anyone | how many of the project's cycles ended by round 1, 2, 3, the person, a rewrite or a timeout |
| `decide <target> <finding> fix` | author | marks a finding for fixing |
| `decide <target> <finding> contest --evidence TEXT` | author | contests a finding |
| `check` | anyone | kind and perspective files: ids unique, `intent` in every size row, size rows within `max_runs` |
| `check --isolation` | anyone | the self-check (The processes code starts) |
| `register <folder>` | another plugin's SessionStart hook | adds that folder as a settings layer |

There is no ruling command. The UserPromptSubmit hook, a guard against accidents (design.md, "Not locked"), reads each
typed prompt: it records a line that starts `fresheyes rule` as a ruling (States), and, when a target waits for the person, adds one line
to that prompt's context: `fresheyes: <target> waits for you (<reason>); fresheyes status <target>`.

**Gates.** `on_request`: the author's `review`, and with `auto_review` `on` or `ask` the automatic review hook (with `ask`, only for a target whose cycle is open). `plugin`: the plugin that registered the kind calls `review`
itself, for example from a background hook.

**Automatic review** (`auto_review`, kinds with gate `on_request`), as truescribe does since its decisions 0015 and 0016
(reported): a target is queued (`<target folder>/queued`) when the session writes it (PostToolUse: Write, Edit, or files a
Bash command changed), when `decide` marks a finding on it, and when a ruling on it is recorded; a quick Stop hook
announces; a background `asyncRewake` Stop hook (time limit 1000 s) takes one queued target per stop, unqueues it, runs
`review` once and exits 2, waking the writer with the output, when `review` exits 1 or 3 or passes with `warnings`, and
0 otherwise; so each change, decision or ruling wakes the writer at most once. It passes the
Stop hook's `transcript_path`: the request is the person's own messages (Card), else intent is `not_judged`, a pass
warning. In `fixing` with
findings unmarked it runs nothing and uses no round. To fit the limit, a review the hook starts runs each step's
processes all at once (`parallel` is `max_runs` for it), so a round is at most three waves of `deadline_s` (fixer,
checks, cause finder: 900 s with the defaults); it starts a wave or a retry only when one more `deadline_s` fits in
the 1000 s, else the round is `incomplete` (States), as it is when the hook is killed anyway.

**Ask first** (`auto_review` `ask`, the default since v0.4.1; the owner: "it should not be that automatic… ask the
user… It should not irritate you on day-to-day work"). Targets are queued as above. A queued target with an open
cycle (one waiting on `review`: `fixing` with every finding marked, `checking`, or a ruling just recorded) is
reviewed by the background hook as with `on`, because the person already let that review start. A queued target with
no open cycle is the quick Stop hook's: it unqueues it, stores the file's sha256 in `<target folder>/asked`, and
blocks the stop once with one line: "fresheyes: <target> was written. Ask the person in one line whether to review
it now; on yes run <bin> review <target>; on no do nothing." A target whose file has the sha256 already in `asked`
is unqueued without asking, so the same change never asks twice; a later change asks again. The learn reminder goes
first; one block per stop. The two Stop hooks split the queue this way, so they never take the same target.

**Adding a kind** (`add-kind`). The `/fresheyes` command and the skill tell the agent: when the person wants a new
kind of review, ask them one question at a time (which files, as a pattern such as `**/notes/*.md`; what to check,
one question per line; how strict by default), then run `add-kind` with the answers; the person never edits a file.
`add-kind --name N --paths GLOB [--paths GLOB…] --check "Q" [--check "Q"…] [--level L] [--project]` writes
`kinds/N.json` (gate `on_request`, `pass_blocking` `Major`; light and medium: `intent` and `N`, 1 run;
strong: `intent`, `N` and `harm`, 2 runs; `default_level` L, else `medium`) and `perspectives/N.md` (items
`N.1`, `N.2`… from the questions, in order) in the user's layer, or with `--project` in the project's. A name that
is taken, not a lowercase word of letters, digits and `-`, or more than 10 questions is refused. It then runs `check`;
when the check fails it removes what it wrote and exits 2 with the problems. The output names both files and the
command that reviews a matching file.

Errors (exit 2): unknown kind; unreadable work; a malformed kind or perspective; the target's lock held by a live
process (`<target folder>/lock` holds the pid; `review` and `decide` take it and free it on exit; a lock whose
pid is gone is removed); `claude` missing or older than 2.1.332; the self-check not passed for this `claude` version.

## Files

**The plugin:** `.claude-plugin/plugin.json` · `bin/fresheyes` · `fresheyes/` (controller, run, cards, check, merge,
states, cause, settings, state, `schemas/`) · `hooks/hooks.json` (SessionStart: front-door path and timeouts;
UserPromptSubmit: rulings, the wait line; PreToolUse: the write lock; PostToolUse and Stop: automatic review) · `hooks/hub.ts` (plugboard; On the hub)
· `commands/fresheyes.md` · `skills/fresheyes/SKILL.md` · `knowledge/` (by default, nothing to switch on: `reviewing-work/` the bank topic's pages, `research/` the two research
pages, `cases/` the two review-round cases, `references/` the excerpts whose licence allows; links rewritten and
personal names and paths removed as design.md says; a phase-5 test fails on a protected excerpt or a personal path) · `defaults/` (`settings.json` with exactly
the keys above, `legacy-userconfig.json` (the hub fields v0.4.1 removed or changed, On the hub), `severities.json`, `kinds/`, `perspectives/`, `steps/`) · `tests/` (with a fake model script).

**Where fresheyes writes, and nowhere else:**
* `<project>/.fresheyes/`, with a `.gitignore` of `*`: per target, `targets/<target>/reviews.jsonl`,
  `lock`, `queued`, `asked` (Ask first), and per cycle `cycle-<n>/list.json`, `round-<r>/<the work's path>` (the copy), `request.md`, `decisions.jsonl`,
  `rulings.jsonl`, `proposals.jsonl`, `report.md`.
* `~/.claude/fresheyes/`: `front-door.json`, `plugins.json`, `isolation.json`, `notices.jsonl`,
  `sessions/<sha256 of the session id>.json` (that session's `transcript_path`, written by the UserPromptSubmit hook;
  in the user's folder because a session may review work in another project folder), and
  `userconfig.json` (the hub's values, if phase 1 finds the program cannot read them). The write lock (PreToolUse) denies
  Write, Edit and NotebookEdit in both folders, and Bash commands whose text names the `.fresheyes` folder or `~/.claude/fresheyes`
(not the project's `.claude/fresheyes/` settings layer).
* `<tmp>/fresheyes-runs/`: run folders, removed when their round ends.

## Build phases and tests

Each phase ends with its own tests passing; fresheyes reviews end to end from phase 4. Every model step in the tests
runs a fake model script through `model_command` (as truescribe's tests do, decision 0005), so the tests give the same
result every time; one end-to-end test runs the real `claude -p`. Each test is written as "test (the harm it prevents)".

| Phase | Builds | Tests |
|---|---|---|
| 1 | state folder, the process command, run folders, the self-check, how code reads `userConfig` | a `userConfig` value set in `/config` reaches `bin/fresheyes` run by the session (a hub switch that changes nothing); a marker outside the run folder, in a CLAUDE.md or from a user hook is not seen (a reviewer reading the author's files or chat); a `claude` older than 2.1.332, or one refusing `--effort` or `--settings`, is refused (every round failing silently); a killed process takes its group with it (orphan processes) |
| 2 | round 1 with the shipped requirements kind file, discovery, check and merge, the list, `incomplete` | a finding with an unknown item or a quote not in the work is dropped (invented findings frozen in); an absence whose words are present is dropped (a false "missing"); duplicates from two runs merge with the highest severity (one problem fixed twice); a process over `max_findings` keeps its most severe and the report says so (silent loss); an `incomplete` round reruns without moving the round number, and a second goes to the person (a cycle stuck for ever); the person's chat words, else the `--request` file, are on every card and first in the report, and with neither the intent items are `not_judged` (a work judged against an unseen request); v0.4's own tests are in `tests/test_request_v4.py` |
| 3 | rounds 2 and 3: decisions, the fixer, grouped fix checks, the break check, change findings, late finds, the round cap, contests, rewrites | a finding found fixed is not checked again (re-reviewing old text); a Major on a changed line blocks with its own id (a fix's damage passing); with `fixer` `fresh`, the fix comes from a fixer process and only code writes it to the target (the writer's session fixing its own work); a fixer edit to any file but its copy is refused, its copy discarded, and the cycle left in a state `review` continues from (a fixer writing outside the target; a cycle with no next state); an author's change that is not a fix of a listed finding, between rounds or while waiting for marks, ends the cycle `rewritten` (new work judged only by the break checker); round 3 without a pass goes to the person (endless rounds); a cycle left with only contests goes to the person (a contest won by default); a rewrite ends the cycle, and a second cycle in a row without a pass goes to the person (rewriting to escape the cap); a target that moved while the fixer ran is not overwritten and the round is `incomplete` (the author's edit lost); a fixer copy over `max_lines` is discarded and the round is `incomplete`, and repeated it reaches the person as `fixer_budget`, where `more_room` doubles the budget (fixes adding new ground; a fix that needs room with no way out); a 10-line copy still has at least 5 lines of room (a budget of zero lines); a late find, a Blocker included, is one report line that neither blocks nor reaches the next cycle, and a cycle after one that did not pass starts with a full discovery (moving goalposts) |
| 4 | failed repairs, the cause finder, the UserPromptSubmit hook and every ruling, the write lock, timeouts, automatic review | with `auto_review` on, a turn that changed a requirements file runs one background review that wakes the writer only on exit 1 or 3 or a pass warning, and with it off nothing runs (a skipped review, or one the person turned off); a queued target is reviewed once and unqueued, a `decide` or a ruling queues it again, and a cycle waiting for the person wakes the writer once, not every stop (a writer woken for ever; a fix round that never starts); a pass with a late Blocker, or with intent `not_judged` on the automatic path, starts its chat line and report with the warning (a skipped check or a late Blocker passed in silence); a hook-started review with `parallel` set reports that the hook ran each wave at once (a hub switch that silently does nothing); a hook killed after the fixer's write-back leaves the target and the round record agreeing (a target changed by a round the record discards); a hook-started round with the defaults ends within 1000 s, and one that cannot, or is killed, is `incomplete` (a hook killed half-written); two failed repairs run a cause finder whose proposal reaches the next fixer's card and the report, and in the cap round the person gets it (the same wall hit again); a failed cause finder is noted and the cycle goes on (a cycle stuck on a cause); a ruling line typed by the person is recorded, and the same line from Bash or a file is not (the author ruling on its own contest); each ruling leads to the state in the rulings table (a cycle with no way out); a session write into `.fresheyes/` or `~/.claude/fresheyes/`, and `rm -rf .fresheyes` with or without the slash, is denied, while a command naming only the project's `.claude/fresheyes/` is not (tampered or deleted verdicts or settings); with `fixer` `author` the command output's `proposals` carries the cause finder's answer (the author fixing blind to the cause); `person_timeout_days` closes the cycle at the next `status` (a cycle open for ever) |
| 5 | settings layers, registered plugins, `check`, the knowledge copy, size of the change after a pass, the hub module | the tests pass with plugboard installed and without it, and with it every `userConfig` field shows on Home, and a `waiting_for_person` or a pass with `warnings` sends one notice whether the author's Bash call or the automatic hook ran `review` (the contract's own check; fresheyes broken without the hub; a person never told on the default path); a `userConfig` field left at its default does not reset a registered plugin's value (the hub silently loosening a plugin's review); a project setting outside what the project layer may set is ignored and reported (a project loosening its review); a stand-in plugin's kind, added with `register`, is reviewed when that plugin calls `review`, and the plugin cannot replace a kind (G6 missing; a plugin loosening a review); a file two kinds match is refused (a project kind taking over another's files); a line matching `secret_patterns` is masked in the report and the chat line (a key leaked into a report); `check` refuses a kind without `intent` or over `max_runs` (A8 unmet, a round that cannot start); a kind's own `severities` reach its cards, a kind without them gets the defaults, and a project layer cannot replace them (one bar for every kind of work; a project loosening its bar); a one-line edit after a pass starts a small cycle on that change (a full rediscovery for every edit); a setting changed mid-cycle waits for the next cycle (a moving bar); a step's model and effort reach the command and an effort above `high` is refused (A12 unmet, the owner's cap broken) |
