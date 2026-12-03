# fresheyes

fresheyes is a Claude Code plugin that reviews work with fresh reviewers: sessions with no chat history, one perspective each.
It sets the pass bar first, finds the problems once with several reviewers, then checks only whether each fix worked and whether it broke anything.
It stops at three rounds and hands what is left to the person, and every rule it follows rests on a knowledge page shipped in `knowledge/`.

**Status:** v0.4.0. 191 tests (189 run by default, 2 live tests with the real `claude`, run before release). New in
v0.4: the work is judged against your own messages in the chat, not the agent's summary, and every finding about the
request quotes your line (below). Tested live: a requirements list re-reviewed with the person's answers in the chat
had 2 of its 3 missed needs found, each quoting the person. Known issue in the tests only: the live test
`LiveAskTest` fails with its temporary home folder on v0.3.0 and v0.4.0 alike, while the ask on review subagents works
in a real install (checked on Claude Code 2.1.334: the agent's review subagent was stopped and it ran fresheyes). New in v0.3: a finding also improves the skill
that caused it (below). Tested live: in 3 of 3 runs the agent saw the skill was
missing the rule, asked the person first, and after the yes fixed the skill and wrote its test case. v0.2 was tested
live end to end: four agents that were never told about fresheyes each used it for their review, and each picked a
level by risk; the hub tab; the weekly report; and the requirements review of v0.1.

**What it reviews:** anything, given as one or more files in the project with `--work`: code, a script, a test plan,
a doc, a screenshot (a file that is not text is read as it is, and the author makes its fixes). Save anything else
(test output, a page) into the project first.

```
/fresheyes review --work tools/backup.sh --work docs/backup.md --ask "a nightly backup that keeps 7 copies" \
    --level strong --why "it deletes files, and other jobs rely on it"
```

**What it is judged against:** your own messages in the chat, read by fresheyes itself, from a few messages before the
work was first touched; `--ask` is the agent's summary, shown in the report but never judged against, and a request
file (`--request`) serves runs with no chat. Every finding about the request quotes your line.

General perspectives fit any work: `asked` (does it do what was asked, and only that), `correct` (wrong, inconsistent
or missing), `harm` (data, security, money and safety, what cannot be undone), and `quick` for the light level.
`--check "a question"` adds checks of your own. **Kinds are presets** for work that comes back often, with their own
perspectives, reviewed by path with `review <file>`: requirements lists (`**/requirements*.md`) are the shipped
example, and a project or plugin can add its own.

## How it works

1. **The pass bar first.** Blocker and Major block, Nits never do; the bar and the level are fixed for the cycle.
2. **Find once, widely.** Fresh `claude -p` processes, one perspective each, as many as the level asks, read only
   copies of the files; code checks each finding's evidence (its file, its quote, its line) and merges them into one
   list.
3. **A fresh fixer fixes.** You mark each finding `fix` or `contest`; a fresh session makes the fixes, within a size
   budget. Contests go to you, never back to a reviewer.
4. **Only two questions after that.** "Is it fixed?" per finding, and "did the fix break anything?" on the changed lines.
   Anything else found late is one line in the report and never blocks.
5. **A fix that fails twice goes to a fresh cause finder**, whose answer goes to the next fixer and to you.
6. **The level's rounds, then you decide.** Two cycles in a row without a pass also come to you.

## The levels

| Level | Reviewers | Rounds | Effort |
|---|---|---|---|
| light | one quick reviewer | 2 | one step lower than the settings |
| medium | asked and correct, once each | 3 | as the settings |
| strong | asked, correct and harm, twice each | 3 | one step higher, never above `high` |

The agent picks by risk, not size: how far a mistake would spread, how long the work will live, who relies on it.
Unsure means one level up, and it says why in `--why`. `level_rules` in the settings fix a minimum by paths or words
("anything under `auth/` is strong"), and the output says when a level was raised. With `confirm_level` set to
`person`, a new review waits until you type `fresheyes rule <id> cycle level <level>`.

## How agents know to use it

* **The guide:** a short page added to every session's context (setting `guide`): what fresheyes is, when to use it,
  the command, the level rule and the marking rules.
* **The ask:** when an agent starts a subagent whose task sounds like a review (`review_words`), fresheyes stops it
  once and asks whether it is a review. If it is, the agent runs `review --work`; if not, it starts the subagent
  again with its description starting "Not a review:". Setting `ask_on_subagent`: `ask`, `note` (log only) or
  `off`.

## Learning from findings

A review fixes the work, but the skill, plugin, character or rule file that made the work keeps its gap, so the same
mistake comes back. When a review that fixed something ends, fresheyes adds a "Learn from it" step: if a source made
the work, it is missing what every future piece of work of this kind should get right (a check the person gave counts,
unless they said it was a one-off). The agent asks the person, and only after their yes fixes that file, adds the case
to its `evals/` (the form `claude plugin eval` runs), and records it with
`fresheyes learned <id> --source <file> --test <case folder>`, or `learned <id> --none --why "..."`. A turn that ends
with the answer missing is stopped once (setting `learn_step`: `ask`, `note` or `off`). The weekly report counts the
share of reviews that fixed their source. fresheyes catches only what it can see: a general error, a written rule, or a
check you give it; a standard that lives only in your head reaches the skill once you state it.

## Measuring it

Every ask and every finished review adds one line to `~/.claude/fresheyes/log-<YYYY-MM>.jsonl` on your machine: the
level and who set it, why, the rounds, how it ended, the findings, the contests, the processes, the time and the cost.
Never file contents; `secret_patterns` are masked. After a review you may type `fresheyes worth <id>
yes|too_much|too_little`.

Once a week (`report_every_days`), the first session start writes `~/.claude/fresheyes/reports/<date>.md` and sends
one notice: the totals, per level the over-picked share (strong reviews that found nothing blocking), the reviews that
missed what a later review found (`missed_window_days`), the noisy share (findings you overruled), the cost per review
and per fix, and each rule of `defaults/report-rules.json` with its number and what to change when it trips.
`fresheyes report` writes one now; `fresheyes status --stats` prints this week's counts.

## Install

```
/plugin marketplace add Dhana009/fresheyes
/plugin install fresheyes@fresheyes
```

Then `/reload-plugins`. Needs Claude Code 2.1.332 or later and `python3`. Installing fresheyes also installs
Anthropic's `skill-creator` (a declared dependency), which the agent uses to fix the skill a finding came from. Review work with
`/fresheyes review --work <file>…`; with automatic review on (the default), a changed requirements file, or a changed
file of an open review, is reviewed when the turn ends.

**Settings:** with [plugboard](https://github.com/Dhana009/plugboard) installed, every simple setting (model and effort
per step, never above `high`; fresh or author fixer; the default level and who confirms it; the guide and the ask;
the report's days; automatic review on or off) is a switch on `/hub`, a fresheyes tab shows the latest reviews and
this week's counts, and a review that waits for you sends a notice. Without it, use `/config` and
`fresheyes status --stats`. `levels`, `level_rules` and `review_words` are set in `~/.claude/fresheyes/settings.json`.

## What is here

* `docs/design/`: the design, the spec, the build plan, and the owner's asks and decisions (`decisions.md`).
* `docs/design/review/`: the records of the design's own review (cycle 1, rounds 1 to 4, and the causes).
* `knowledge/reviewing-work/`: the knowledge pages each rule of the loop rests on (`index.md` is the map).
* `knowledge/references/`: the excerpts and study notes those pages cite; `LICENSES.md` says which are copied and which are stubs.
* `knowledge/research/`: the research behind the pages: what goes wrong when agents review, why review rounds never end,
  and how deep a review should go and when to review.
* `NEXT.md`: asks held for the next version.

## Credits

* Built on the [Elephant-Goldfish Model](https://github.com/google/elephant-goldfish-model) by Google (Apache-2.0).
* Plugs into plugboard, built on [claude-mods](https://github.com/Plagemes/claude-mods) by Plagemes (MIT).

See `NOTICE`. Licensed under the MIT licence (`LICENSE`).
