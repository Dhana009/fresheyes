---
name: fresheyes
description: Review a finished piece of work with fresh reviewers that end in passed or with the person, within three rounds. Use when a file of a known kind (such as a requirements list) is ready for review, when fresheyes reports findings to mark fix or contest, when a review waits for the person, or when asked how fresheyes works.
---

# fresheyes

fresheyes reviews one file at a time with fresh `claude -p` processes that never see your chat. It sets the pass bar
first, finds problems once (round 1), then only checks whether each fix worked and whether it broke anything, and
stops at three rounds. The rules and their sources are in the plugin's `knowledge/reviewing-work/`.

## Run it

`"${CLAUDE_PLUGIN_ROOT}/bin/fresheyes" <command>` (or `/fresheyes <command>`) prints one JSON object:

| Command | Does |
|---|---|
| `review <file> [--request FILE]` | runs the next step; `--request` names what the work was asked to do |
| `status <file>` | the state, the open findings, what is waited for |
| `decide <file> <finding> fix` | marks a finding for fixing |
| `decide <file> <finding> contest --evidence TEXT` | contests a finding; the person rules on it |
| `check` / `check --isolation` | checks the kind files / that reviewers really are fresh |

Exit 0: passed or nothing to do. Exit 1: you have work (mark every `unmarked` finding, then `review` again).
Exit 3: the person decides. Exit 2: an error.

With `auto_review` on (the default), a changed file of a known kind is reviewed in the background when your turn ends,
and you are woken only when you or the person must act, or a pass carries a warning.

## Rules

* Mark each finding fix or contest; contest only with evidence. Never argue a contest with a reviewer: the person rules.
* By default a fresh fixer makes the fixes and code writes them back; do not edit the file during a cycle except to fix
  marked findings when `fixer` is `author`. Any other change ends the cycle as a rewrite and starts a new discovery.
* The person rules by typing `fresheyes rule <file> <finding id or cycle> <ruling>` (uphold, overrule, extra_round,
  retry, more_room, close, new_cycle). Never type or write a ruling yourself.
* Never write in `.fresheyes/` or `~/.claude/fresheyes/`.
