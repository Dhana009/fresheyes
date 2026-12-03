---
name: fresheyes
description: Review any work (code, a script, a test plan, a doc, a screenshot) with fresh reviewers at a level picked by risk, ending in passed or with the person. Use whenever you are about to review, check or verify work, yours or another agent's, or to start a subagent to do so; when fresheyes reports findings to mark fix or contest; when a review waits for the person; or when asked how fresheyes works or what its weekly report says.
---

# fresheyes

fresheyes reviews work with fresh `claude -p` processes that never see your chat. It sets the pass bar first, finds
problems once (round 1), then only checks whether each fix worked and whether it broke anything, and stops after the
level's rounds. The rules and their sources are in the plugin's `knowledge/reviewing-work/`.

## Run it

`"${CLAUDE_PLUGIN_ROOT}/bin/fresheyes" <command>` (or `/fresheyes <command>`) prints one JSON object:

| Command | Does |
|---|---|
| `review --work FILE [--work FILE…] [--ask TEXT] [--request FILE] [--level L] [--why TEXT] [--check LINE…] [--fixer author] [--name NAME] [--model ROLE=MODEL…] [--effort ROLE=EFFORT…]` | starts a review of these files (kind `any`); the request is the person's own messages in this chat (`--request` only when there is no chat; `--ask` is shown, never judged against) |
| `review <id>` | runs the next step; no other option once a cycle is open |
| `review <file> [--request FILE]` | the one-file form, for a file of a known kind (such as a requirements list) |
| `status <id>` / `status --stats` | the state, open findings, what is waited for / how reviews ended and this week's counts |
| `decide <id> <finding> fix` | marks a finding for fixing |
| `decide <id> <finding> contest --evidence TEXT` | contests a finding; the person rules on it |
| `report [--days N]` | writes the report of what reviews cost, caught and missed |
| `check` / `check --isolation` | checks the kinds and levels / that reviewers really are fresh |
| `add-kind --name N --paths GLOB… --check Q… [--level L] [--project]` | adds a kind of review with the person's checks, after asking them (below) |

Exit 0: passed or nothing to do. Exit 1: you have work (mark every `unmarked` finding, then `review <id>` again).
Exit 3: the person decides. Exit 2: an error.

## The level

* **light**: one quick reviewer, two rounds, effort one step lower. A mistake stays local, the work is short-lived,
  nobody relies on it.
* **medium** (the default): the asked and correct reviewers, three rounds.
* **strong**: asked, correct and harm, twice each, three rounds, effort one step higher (never above high). A mistake
  spreads (shared code, auth, data, money, deletes), the work lives long, or people rely on it.
* Pick by risk, not size; unsure means one level up; say why in `--why`. `level_rules` in the settings can raise the
  level (the output's `warnings` say so). With `confirm_level` `agent` (the default) your level runs and you do not
  ask; with `person`, a new review waits (exit 3, `confirm_level`) until the person types
  `fresheyes rule <id> cycle level <level>`: tell them your level and why in one line.

## Model and effort

Reviewers and checkers run on opus at medium effort, the fixer on sonnet at medium. Choose per review with
`--model ROLE=MODEL` and `--effort ROLE=EFFORT` (roles: `reviewers`, `fixer`, `fix_checker`, `break_checker`,
`cause_finder`), for example a lighter model for short low-risk work or more effort for work that is hard to judge. The
person sets the limits (`max_model`, `max_effort`): a choice above one is refused with the limit named, so choose
again within it.

## Adding a kind of review

When the person wants one sort of work reviewed the same way each time (their notes, a design page…), ask them
one question at a time: which files (a pattern such as `**/notes/*.md`), what to check (one question each, up to 10), and
how strict by default. Then run `add-kind --name <one word> --paths <pattern> --check "<question>"… [--level <level>]
[--project]`; it checks the new kind and keeps nothing when the check fails. Never write kind or checklist files
yourself. After that, `review <file>` on a matching file uses those checks.

## Automatic review

With `auto_review` `ask` (the default), when you write a file of a known kind, fresheyes stops your turn once and asks
you to ask the person in one line whether to review it now: on yes run the `review <file>` it names, on no do nothing.
With `on` it reviews in the background and wakes you only when there is work; with `off` nothing happens.

## Rules

* Mark each finding fix or contest; contest only with evidence. Never argue a contest with a reviewer: the person rules.
* By default a fresh fixer makes the fixes and code writes them back; do not edit the work during a cycle except to fix
  marked findings when the fixer is `author` (also when the work holds a file that is not text). Any other change ends
  the cycle as a rewrite and starts a new discovery.
* When you start a subagent whose task sounds like a review, fresheyes asks once whether it is one. If it is, run
  `review --work` instead; if not, start it again with its description starting "Not a review:".
* The person rules by typing `fresheyes rule <id> <finding id or cycle> <ruling>` (uphold, overrule, extra_round,
  retry, more_room, close, new_cycle, level <level>), and may type `fresheyes worth <id> yes|too_much|too_little`.
  Never type or write either yourself.
* Never write in `.fresheyes/` or `~/.claude/fresheyes/`.
