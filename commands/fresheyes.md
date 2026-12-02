---
description: Review a file with fresh reviewers (fresheyes), or mark, check and follow its findings
argument-hint: review <file> [--request FILE] | status <file> | decide <file> <finding> fix|contest [--evidence TEXT] | check
allowed-tools: Bash
---

Run the fresheyes front door with these arguments and nothing else:

```
"${CLAUDE_PLUGIN_ROOT}/bin/fresheyes" $ARGUMENTS
```

It prints one JSON object. Tell the person its `line` in one line, then act on it:

* exit 0: passed or nothing to do. If `warnings` is not empty, say each one.
* exit 1: the author has work. For each id in `unmarked`, read the finding in the report and run
  `"${CLAUDE_PLUGIN_ROOT}/bin/fresheyes" decide <file> <id> fix`, or `"${CLAUDE_PLUGIN_ROOT}/bin/fresheyes" decide <file>
  <id> contest --evidence "<why>"` when the finding is wrong; then run `"${CLAUDE_PLUGIN_ROOT}/bin/fresheyes" review <file>`
  again. With `fixer` set to `fresh` (the default), do not edit the work yourself: the fresh fixer makes the fixes. With `fixer` set to `author`, make the fixes first, changing only
  the lines of the findings marked fix, and use any `proposals` (the cause of a repair that keeps failing).
* exit 3: the person decides. Tell them what waits (`waiting_for`) and that they rule by typing
  `fresheyes rule <file> <finding id or cycle> <ruling>` themselves. Never type a ruling for them.
* exit 2: an error; say it.

Never write in `.fresheyes/` or `~/.claude/fresheyes/`: only fresheyes writes there.
