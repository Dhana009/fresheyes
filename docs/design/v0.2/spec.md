# fresheyes v0.2: the specification (changes to v0.1)

**Status: Agreed (2026-12-03)** · Owner: the owner · Last checked: 2026-12-03

The details a builder needs for [design.md](design.md), written as changes to the v0.1 spec ([../spec.md](../spec.md)).
Everything not named here stays as v0.1 has it. Where this file and the v0.1 spec disagree, this file wins.

## 1. A review of several files

**Id.** A review is named by an id. For the v0.1 form `review <file>` the id is the file's project-relative path, as
before. For `--work` it is `--name` when given (`[a-z0-9-]{1,40}`), else `w-` plus the first 8 hex digits of the
sha256 of the sorted project-relative paths joined by newlines. Its folder is `.fresheyes/targets/<id with / written as __>/`.
`.fresheyes/index.json` maps each work path to the ids of its open cycles, so the PostToolUse queue finds the review a
written file belongs to.

**Command line** (added to the v0.1 table):

| Command | Does |
|---|---|
| `review --work PATH [--work PATH…] [--ask TEXT \| --request FILE] [--level light\|medium\|strong] [--why TEXT] [--check "LINE"…] [--fixer author] [--name NAME]` | starts a review of these files with kind `any`, or runs its next step when the same id has an open cycle (then only the id is read; any other option given is refused, exit 2, so a cycle's bar cannot change) |
| `review <id>`, `status <id>`, `decide <id> …` | as v0.1, with an id in place of the target |
| `report [--days N]` | writes the report now (part 5) and prints its path |
| `status --stats` | as v0.1, plus the counts of part 5 for the last 7 days |

`--ask` is kept as `cycle-<n>/request.md` like `--request`. Each `--check` line is `<question>`, numbered
`own.1`, `own.2`… in the order given (at most 10). Paths must be files inside the project. A missing path, a path
outside the project, or one a kind's `deny_paths` match is exit 2.

**Copies and locations.** Each round copies every work file under its project-relative path. A finding's
`location.file` must be one of the work's paths, or code drops the finding as invented. `changes.md` lists the
changed lines of every file under a heading per file.
A file is text when it decodes as UTF-8 and holds no NUL byte. A non-text file is copied for reading. Its findings
have `line: null` and an `absence` or a `quote` of null, with `evidence` naming what was seen. When the work holds a
non-text file, the cycle's fixer is `author`, and the output says why.

**Fixer over several files.** The fixer's `touch_only` lists every text work file's copy. `stop.max_lines` becomes a
map, file to budget, by the v0.1 rule per file. The write-back, the moved check and the rewrite check run per file.
The rewrite share is over the lines of all the work's text files.

**Write lock and queue.** As v0.1, keyed by id. The PostToolUse queue marks every open id whose work holds the written
path.

## 2. The `any` kind and its perspectives

`defaults/kinds/any.json`:
```json
{"name":"any","paths":[],"gate":"on_request","assumptions_from":null,"request_from":null,"pass_blocking":"Major",
 "levels":{"light":{"perspectives":["quick"],"runs":1},
           "medium":{"perspectives":["asked","correct"],"runs":1},
           "strong":{"perspectives":["asked","correct","harm"],"runs":2}},
 "default_level":"medium"}
```
A kind with `paths` `[]` is never matched by a path, and is used only by `--work` (always `any`) or a plugin's call.

The perspectives (`defaults/perspectives/`, each with `knowledge` naming the pages it rests on):
```
- quick.asked: Does the work do what was asked, and nothing it ruled out?
- quick.wrong: Is anything in it wrong, false or broken?
- quick.missing: Is anything it needs missing, or does any part contradict another?
- quick.harm: Could it hurt someone's data, money, security or safety, or do something that cannot be undone?
- asked.need: Does the work do what the request asks for?
- asked.scope: Does it stay inside what was asked, adding nothing unasked?
- asked.ruled-out: Does it avoid what the request rules out?
- correct.wrong: Is any statement, step or line in it wrong, false or broken?
- correct.inconsistent: Does any part contradict another part?
- correct.missing: Is anything the work needs to do its job missing?
- harm.data: Could it lose, leak or corrupt data?
- harm.security: Could it let someone do what they should not (access, secrets, permissions)?
- harm.money-safety: Could it cost money or hurt someone's safety?
- harm.irreversible: Does it do anything that cannot be undone, without a way back?
```
`own` is built from `--check` and joins every level's perspectives with `runs` 1. With no request (`--ask`,
`--request` or a request section), the `asked` and `quick.asked` items are `not_judged`, as v0.1 does with intent.

**The requirements kind** replaces `by_size` with `levels`: light `["intent","ears"]` with runs 1, medium
`["intent","ears","whole-list"]` with runs 1, strong the same three with runs 2, and `default_level` `medium`. Every
kind's every level includes the kind's request perspective (`intent`, or `asked`/`quick` for `any`); `check`
refuses one that does not. `check` refuses a level whose perspectives × runs exceed `max_runs`.

## 3. Levels

**Settings** (added): `levels`, the dials of each level:
```json
{"light":{"round_cap":2,"effort_shift":-1},"medium":{"round_cap":3,"effort_shift":0},"strong":{"round_cap":3,"effort_shift":1}}
```
`effort_shift` moves every step's effort one step on `low` → `medium` → `high`, clamped to that range, so `high`
is never passed. The level's `round_cap` replaces the `round_cap` setting for the cycle. `by_size`, the size rule
after a pass, and `runs_per_perspective` are removed. After a pass, the next cycle still reports round-1 findings only
on the changed lines, as v0.1 does.

| Key | Meaning | Default |
|---|---|---|
| `levels` | as above | as above |
| `default_level` | used when neither `--level` nor the kind gives one | `medium` |
| `level_rules` | a list of `{"paths":[globs],"words":[words],"min":"<level>"}`. A rule applies when any work path matches a glob or any word appears in the ask (whole word, any case). The highest `min` of the rules that apply is the floor | `[]` |
| `confirm_level` | `agent`: the picked level runs. `person`: a new cycle waits (reason `confirm_level`) until the person rules a level | `agent` |

**The level of a cycle,** fixed when it starts: the `--level` given, else the kind's `default_level`, else
`default_level`. Then it is raised to the floor of `level_rules`, and the output's `warnings` say `raised to <level> by
level_rules`. It is recorded with `level_by`: `agent`, `default`, `rule` or `person`. A registered plugin or the
project may add `level_rules` and raise a kind's `default_level`, but never lower it (the v0.1 "only add" rule).

**Ruling** (added): `level <light|medium|strong>` on `cycle`, accepted when the reason is `confirm_level`. Its
effect: the cycle runs at that level, `level_by` `person`, and round 1 starts at the next `review`. A level below the
floor is refused.

## 4. The guide and the ask

**Guide.** `defaults/guide.md`, at most 40 lines, Markdown. It covers:
* what fresheyes is;
* "Use it whenever you are about to review, check or verify work, yours or another agent's, or to start a subagent to
  do so";
* the command, with one `--work` example;
* the level rule (spread, life, who relies; unsure means one level up; say why in `--why`);
* mark each finding fix or contest, do not edit during a cycle with the fresh fixer, the person rules.

The SessionStart hook adds it with `additionalContext` on every source (startup, resume, clear, compact) when
`guide` is true. It is never added inside fresheyes' own processes (`FRESHEYES_INNER`).

**Ask.** `hooks.json` gains a PreToolUse entry, matcher `Agent|Task`, running `fresheyes.hook_subagent`:
1. It exits 0 at once when `FRESHEYES_INNER` is set or `ask_on_subagent` is `off`.
2. The text is `tool_input.description` + newline + `tool_input.prompt`. A match is any of `review_words` as a
   whole word or phrase, in any case.
3. With no match, it allows (exit 0) and logs nothing.
4. With a match, it first checks `tool_input.description`. When it starts with `Not a review:` (any case), the
   agent has answered the ask, so the hook allows and logs `ask_declined`. Otherwise it takes key = sha256 of the
   text, and when the key is already in `.fresheyes/asked/<session id>.txt` it allows and logs `ask_passed` (a
   retry with no answer). A retry never blocks twice, but the log tells the two apart. Otherwise, with `ask`, it
   writes the key and denies, with the ask as the reason, and logs `ask`. With `note`, it allows and logs
   `ask_noted`.
5. The reason text is in `defaults/ask.md`, under 12 lines. It starts as a question, not an error: "fresheyes asks:
   is this subagent a review of work?" It names the matched words. **If yes**, it gives the `--work` line to run
   instead. **If no**, it says to start the subagent again with its description starting `Not a review:`. It never
   offers a plain retry as the way out. (Live check, 2026-12-03: a reason that offered "start the same subagent again"
   was taken by an agent whose task *was* a review, and Claude Code shows any deny reason under "PreToolUse:Agent hook
   error:", so the text must open with the question.)
6. Any error: allow, and write one line to `~/.claude/fresheyes/errors.log`.

A `review` that starts a new cycle in a session with an `ask` logged in the last 30 minutes records
`after_ask: true`.

| Key | Meaning | Default |
|---|---|---|
| `guide` | add the guide at session start | `true` |
| `ask_on_subagent` | `ask`, `note` or `off` | `ask` |
| `review_words` | the words and phrases that make a subagent task sound like a review. Bare words such as "check", "verify", "assess", "evaluate", "inspect" and "QA" are left out, because everyday helper tasks use them ("check where this function is used") | `["review","re-review","code review","audit","critique","proofread","look over","find problems","find bugs","find issues","find gaps","second opinion","check for problems","check for bugs","check for issues","check for errors","check for gaps","sanity check","verify the fix","verify the work"]` |

## 5. The log and the report

**Log** `~/.claude/fresheyes/log-<YYYY-MM>.jsonl`, append-only. Code writes it, and the write lock already covers
the folder. The lines:
```json
{"at":"2026-12-03T10:00:00Z","event":"ask","session":"…","project":"/abs/proj","text_hash":"…","words":["review"]}
{"at":"…","event":"ask_passed","session":"…","project":"…","text_hash":"…"}
{"at":"…","event":"cycle_end","project":"…","id":"w-1a2b3c4d","cycle":1,"kind":"any","level":"strong",
 "level_by":"agent","level_asked":"strong","why":"auth change, other services rely on it","started_by":"request",
 "after_ask":true,"files":3,"text_lines":412,"rounds":2,"ended_by":"round_2",
 "found":{"Blocker":0,"Major":3,"Nit":2},"round1_blocking":3,"fixed":3,"contested":0,"upheld":0,"overruled":0,
 "late_finds":1,"processes":9,"seconds":184,"cost_usd":0.61,"missed_from":[]}
{"at":"…","event":"worth","project":"…","id":"w-1a2b3c4d","cycle":1,"answer":"too_much"}
```
`started_by`: `request`, `auto` or `plugin`. `cost_usd` is the sum of `total_cost_usd` over the cycle's
processes (null when a reply has none, and the report says how many were missing). `why` is masked by
`secret_patterns` and cut to 200 characters.

`missed_from` lists `{"id","cycle","level"}` of an earlier passed cycle within `missed_window_days`. A match needs
three things: the earlier cycle's work shared a file with this one, this cycle's round 1 found a Blocker or Major
there, and the quoted line was in that earlier cycle's last copy, unchanged.

**Worth.** The UserPromptSubmit hook records a line the person types, `fresheyes worth <id> yes|too_much|too_little`,
as a `worth` event, read like a ruling (Bash and files never count). The wait line of v0.1 gains: "worth it? type
fresheyes worth <id> yes|too_much|too_little". Each cycle end also adds the same one line to the chat output.

**Report.** `fresheyes report` reads the log lines of the last `report_every_days` and writes
`~/.claude/fresheyes/reports/<YYYY-MM-DD>.md`:
1. Totals:
   * asks, asks passed, reviews started, of them after an ask;
   * passed, sent to the person, closed;
   * processes, cost, time.
2. Per level:
   * reviews and who set the level (agent, default, rule, person);
   * over-picked share: strong with `round1_blocking` 0;
   * missed count, printed as "X missed of Y looked at again". Y is the passed cycles at this level whose files a later
     cycle reviewed within `missed_window_days`, and the line adds "Z never looked at again". The `too_little` worth
     answers stand beside it, because they are misses the person saw;
   * noisy share: overruled ÷ found blocking;
   * cost per review, and cost per blocking finding fixed;
   * worth answers.
3. The rules: each line of `defaults/report-rules.json`, `{"metric","above"|"below","value","then"}`, printed with
   its number and, when it trips, ⚠ and its `then` text. The shipped rules:

| Metric | Trips at | Then |
|---|---|---|
| over-picked share at strong | above 0.6 | lower strong's runs, or tighten `level_rules` |
| missed count at light | above 0 | add a `level_rules` floor for those paths |
| noisy share at any level | above 0.3 | read the overruled findings, and rewrite those perspectives |
| ask passed share | above 0.5 | narrow `review_words` |
| reviews after an ask, share of asks | below 0.2 | read the guide and the ask, and find why agents pass |
| ask passed with no answer, share of asks | above 0.2 | reword `ask.md`: agents are going around it |

4. A closing note: "missed counts only problems a later fresheyes review found. Before lowering a level because missed
   is low, check how many of its reviews were looked at again".

The SessionStart hook runs it when the newest report is older than `report_every_days` and the log has lines since. It
then appends one notice to `notices.jsonl` (level `info`, "fresheyes weekly report ready", the path), which
`hub.ts` sends like the v0.1 notices. Reading costs one month's file or two at most, so a year of use stays fast.

| Key | Meaning | Default |
|---|---|---|
| `report_every_days` | days between reports | 7 |
| `missed_window_days` | how far back a later finding counts as missed | 14 |

## 6. The hub tab

`hub.ts` calls `hubHello` with a tab `{id: "fresheyes", title: "fresheyes"}` when plugboard's contract has
`registerTab`. It draws two parts:
* the latest 20 `cycle_end` lines, each showing the id, level, `level_by`, `ended_by` and cost;
* this week's totals (part 5, item 1), plus a line with the path of the newest report.

It re-reads the log when the tab opens and after each notice. The new `userConfig` fields, each settable on Home:
* `default_level` (`light`, `medium`, `strong`);
* `confirm_level` (`agent`, `person`);
* `guide` (on/off);
* `ask_on_subagent` (`ask`, `note`, `off`);
* `report_every_days` and `missed_window_days`.

`level_rules`, `levels` and `review_words` stay in files. `runs_per_perspective` and `round_cap` are removed from
`userConfig` (now in `levels`).

## 7. Knowledge, skill, command, README

* `knowledge/research/review-depth-and-when-to-review.md` (the research, scrubbed of personal paths), and a new page,
  `knowledge/reviewing-work/review-depth-follows-risk.md`: depth by risk, not size; unsure means up; fixed floors over
  judgment; sources. The `any` perspectives and `guide.md` name it.
* `skills/fresheyes/SKILL.md` and `commands/fresheyes.md`: the `--work` form, levels, `report`, `worth`.
* README:
  * "What it reviews": anything, with `--work`. Kinds are presets, and requirements is one example.
  * the levels;
  * the guide and the ask;
  * measuring and the weekly report.
* NEXT.md: drop the "more review types" line.

## 8. Files

Added:
* `defaults/kinds/any.json` and `defaults/perspectives/{quick,asked,correct,harm}.md`;
* `defaults/guide.md`, `defaults/ask.md` and `defaults/report-rules.json`;
* `fresheyes/hook_subagent.py`, plus a log and a report module;
* the knowledge pages above.

New places fresheyes writes:
* `~/.claude/fresheyes/log-*.jsonl`, `reports/` and `errors.log`;
* `<project>/.fresheyes/asked/` and `index.json`.

## 9. Build phases and tests

Each test is written "test (the harm it prevents)", with the fake model of v0.1. Earlier phases' tests keep passing.

| Phase | Builds | Tests |
|---|---|---|
| 1 | review ids, `--work` over several files, kind `any` and its perspectives, levels in place of size rows, `level_rules`, `confirm_level` and the `level` ruling, non-text files | a 3-file review finds, fixes and passes with findings located in two files (one-file limit); a finding naming a file outside the work is dropped (invented locations); `--level light` on a path a rule makes strong runs strong and warns (a risky change reviewed lightly); `confirm_level` `person` waits and the `level` ruling starts it, and a ruling below the floor is refused (the person skipped, or a floor bypassed); a work with a PNG runs with fixer `author` and says so (a fixer editing a binary); options after the cycle started are refused (a bar changed mid-cycle); `check` refuses a level without the request perspective or over `max_runs` (a round that cannot start); `review <file>` of a requirements file still works with levels (v0.1 users broken); effort is shifted and never above `high` (the owner's cap) |
| 2 | the guide, the ask hook, `ask`/`note`/`off`, `after_ask` | the guide is in context at startup and after compact, and not in an inner process (agents never told; reviewers biased); a task with "review" is denied once with the ask, a description starting "Not a review:" passes as `ask_declined`, and an unanswered identical retry passes as `ask_passed` (an agent blocked for ever; a way around the ask that is not counted); the live check passes only when the agent, given a review task, runs `fresheyes review` (an ask that agents go around); a task without a review word passes with no log line (asking about every subagent); `note` and `off` never deny (a setting ignored); a hook error allows and writes `errors.log` (a broken hook stopping work); a live check that a deny reason reaches the calling agent as text (an ask nobody reads) |
| 3 | the log, cost capture, `missed_from`, `worth`, `report`, the weekly notice, `status --stats` | each cycle end writes one line with every field (nothing to measure); `cost_usd` sums the processes' `total_cost_usd` (cost unknown); a later cycle finding a Major on an unchanged line of an earlier passed cycle's file records `missed_from` (misses invisible); a changed line does not count (blaming the earlier review for new text); `worth` typed by the person is logged and from Bash is not (answers forged); the report trips a rule above its value and shows ⚠ with its then-text (a number with no action); the SessionStart hook writes the report once per period and one notice (no report, or one every session); `why` with a key in it is masked (a secret in the log) |
| 4 | the hub tab, `userConfig` fields, knowledge pages, skill, command, README, NEXT | the tab lists the latest reviews from a stand-in log with plugboard, and fresheyes works without it (hub coupling); every new `userConfig` field reaches the settings (a switch that does nothing); the knowledge test of v0.1 passes with the new pages (a protected excerpt or personal path shipped) |
| 5 | live tests and release | see [plan.md](plan.md) |
