---
description: Review any work with fresh reviewers (fresheyes), or mark, check and follow its findings, or write the report
argument-hint: review --work FILE [--work FILE…] --ask TEXT --level light|medium|strong --why TEXT [--model ROLE=MODEL] [--effort ROLE=EFFORT] | review <id> | status <id> | decide <id> <finding> fix|contest [--evidence TEXT] | report | check | learned <id> --source FILE [--test DIR] | learned <id> --none --why TEXT | add-kind --name N --paths GLOB --check Q [--level L] [--project]
allowed-tools: Bash
---

Run the fresheyes front door with these arguments and nothing else:

```
"${CLAUDE_PLUGIN_ROOT}/bin/fresheyes" $ARGUMENTS
```

It prints one JSON object. Tell the person its `line` in one line, then act on it. `<id>` is the `target` in the
output: a `--work` review's id (`--name`, else `w-` and 8 hex digits), or the file of the one-file form.

* A new review of any work: `review --work <file> [--work <file>…] --ask "<what was asked>" --level light|medium|strong
  --why "<the risk>"`, with `--check "<a question>"` (up to 10) for checks of your own. The request is the person's own messages in
  this chat, read by fresheyes; `--ask` is your summary, shown in the report only. Pick the level by risk: light
  when a mistake stays local, short-lived and nobody relies on it; strong when it spreads, lives long or people rely on
  it; medium otherwise; unsure means one level up. The settings may raise it; `warnings` say so.
* Model and effort: reviewers and checkers run on opus at medium, the fixer on sonnet at medium. Choose per review with
  `--model ROLE=MODEL` and `--effort ROLE=EFFORT` (roles: `reviewers`, `fixer`, `fix_checker`, `break_checker`,
  `cause_finder`; repeatable), for example a lighter model for short low-risk work or more effort for work that is hard
  to judge. A choice above the person's `max_model` or `max_effort` is refused (exit 2, naming the limit): choose
  again within it.
* The level: with `confirm_level` `agent` (the default) your level runs and you do not ask. With `person`, a new
  review waits (exit 3, `waiting_for` `confirm_level`): tell the person your level and why in one line; the cycle
  waits until they type `fresheyes rule <id> cycle level <level>`.
* A new kind of review: when the person wants one sort of work reviewed the same way each time (their notes, a design
  page…), ask them one question at a time: which files (a pattern such as `**/notes/*.md`), what to check (one question
  each, up to 10), and how strict by default (light, medium or strong). Then run `add-kind --name <one word> --paths
  <pattern> --check "<question>" [--check …] [--level <level>] [--project]` (`--project`: this project only).
  Never write kind or checklist files yourself. On exit 2, tell the person the problem and ask again.
* When fresheyes says a file was written and asks you to ask the person: ask in one line whether to review it now; on
  yes run the `review <file>` it names; on no do nothing.
* exit 0: passed or nothing to do. If `warnings` is not empty, say each one.
* exit 1: the author has work. For each id in `unmarked`, read the finding in the report and run
  `"${CLAUDE_PLUGIN_ROOT}/bin/fresheyes" decide <id> <finding> fix`, or `… decide <id> <finding> contest --evidence
  "<why>"` when the finding is wrong; then run `"${CLAUDE_PLUGIN_ROOT}/bin/fresheyes" review <id>` again, with no other
  option (a cycle's bar is fixed once it starts). With the fresh fixer (the default), do not edit the work yourself.
  With `fixer` `author` (also when the work holds a file that is not text), make the fixes first, changing only the
  lines of the findings marked fix, and use any `proposals`.
* exit 3: the person decides. Tell them what waits (`waiting_for`) and that they rule by typing
  `fresheyes rule <id> <finding id or cycle> <ruling>` themselves (`confirm_level`: `fresheyes rule <id> cycle level
  <level>`). Never type a ruling for them. After a review ends, the person may type `fresheyes worth <id>
  yes|too_much|too_little`; never type it for them.
* `report [--days N]` writes the report of what reviews cost, caught and missed now, and prints its path.
* When the output has `learn` (a review that fixed something ended): if a skill, plugin, character or rule file made the
  work, fix that file and add the case to its `evals/`, then run `learned <id> --source <file> --test <case folder>`;
  otherwise `learned <id> --none --why "..."`.
* exit 2: an error; say it.

Never write in `.fresheyes/` or `~/.claude/fresheyes/`: only fresheyes writes there.
