# fresheyes

fresheyes is a Claude Code plugin that reviews work with fresh reviewers: sessions with no chat history, one perspective each.
It sets the pass bar first, finds the problems once with several reviewers, then checks only whether each fix worked and whether it broke anything.
It stops at three rounds and hands what is left to the person, and every rule it follows rests on a knowledge page shipped in `knowledge/`.

**Status:** v0.4.2 (what's new is just below). 243 tests (241 run by default, 2 live tests with the real `claude`).
New in v0.4.1: automatic
review asks you first; the hub shows four switches (automatic review, who confirms the level, the most capable model
and the highest effort); the agent chooses the model and effort per review within them, with reviewers on opus by
default; and `add-kind` adds a kind of review after the agent asks you what to check (Settings, below). New in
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

## What's new in 0.4.2

* **Fixing by cause.** After the reviewers report, one more fresh agent groups the findings by their cause: often
  several findings come from one wrong idea. The fixer then fixes one cause at a time, the most serious first, and
  updates every file of the work that mentions what it changes.
* **One checker per cause.** After each cause's fix, one checker asks for that cause only: is each of its findings
  fixed, and did this change break anything? It reads only the changed parts and the lines the findings quote, not
  the whole files, so it is cheap.
* **A fix is kept when its findings are fixed.** If the fix also broke something small, that break joins the same
  cause and is fixed in the same round. Only a fix that leaves its findings unfixed, or breaks something serious, is
  thrown away.
* **Recheck after hand fixes.** If you fix the findings yourself (`--fixer author`), run
  `fresheyes recheck <id> --fixed <finding id>`: only those findings are checked, and your edit is checked for
  breaks. It no longer counts as a rewrite that starts the whole review again. Edits far from every finding you named
  are listed as new work, not reviewed.
* **A money limit per review**, by level: light USD 1, medium USD 5, strong USD 12 (setting `money_limit_usd`).
  It counts the whole review. When the limit is reached, the review stops before its next step and waits for you,
  keeping everything it did; raise the limit and run `review` again to go on from there.

All of this is on by default (setting `pilot_causes`); set it to `false` for the 0.4.1 way.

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
   With `pilot_causes` (the v0.5 pilot, on by default), a synthesizer first groups the findings by cause; the fixer then
   fixes one cause at a time, Blockers first, in every file of the work. One checker per cause then says whether each
   finding is fixed and names any break with the changed lines behind it. A fix is kept when its findings are fixed, no
   break it caused is a Blocker, and your `test_command` (if set) passes in a throwaway copy; its other breaks join
   the cause and are fixed at once, one more try.
   With `--fixer author`, fix by hand and run `fresheyes recheck <id> --fixed <finding id> [--fixed ...]`: only the
   named findings are checked, plus one break check on your edit; it is never treated as a rewrite, and edits far
   from every named finding are listed as new work, not reviewed.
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

Then `/reload-plugins`. If Claude Code says `skill-creator` is not installed (a profile without Anthropic's official
marketplace, checked in a clean profile on 2026-12-03), run `/plugin marketplace add anthropics/claude-plugins-official`
first, then install again. Needs Claude Code 2.1.332 or later, `python3`, and a logged-in Claude Code (the reviewers
are `claude -p` processes). Installing fresheyes also installs
Anthropic's `skill-creator` (a declared dependency), which the agent uses to fix the skill a finding came from. Review work with
`/fresheyes review --work <file>…`; when the agent writes a requirements file (or another kind you added), it asks you whether to review it; a changed
file of an open review is reviewed when the turn ends (switch `auto_review`).

## Settings

**On the hub** ([plugboard](https://github.com/Dhana009/plugboard)'s `/hub`, or `/config` without it), four switches:

| Switch | What it decides | Default |
|---|---|---|
| `auto_review` | a written file of a known kind: `ask` (the agent asks you first), `on` (reviewed in the background), `off` | `ask` |
| `confirm_level` | `agent`: the agent's level runs; `person`: a new review waits until you type `fresheyes rule <id> cycle level <level>` | `agent` |
| `max_model` | the most capable model any reviewer, fixer or checker may use: `haiku`, `sonnet`, `opus` | `opus` |
| `max_effort` | the highest thinking effort any of them may use: `low`, `medium`, `high` (never above high) | `high` |

With plugboard, a fresheyes tab shows the latest reviews and this week's counts, and a review that waits for you sends
a notice.

**The agent chooses per review:** the level and why (`--level`, `--why`), checks of its own (`--check`), who fixes
(`--fixer`), and the model and effort per role (`--model reviewers=opus`, `--effort fixer=low`; roles: `reviewers`,
`fixer`, `fix_checker`, `break_checker`, `cause_finder`). A choice above your `max_model` or `max_effort` is
refused, so it picks again within them.

**Adding a kind of review:** tell the agent what you want reviewed (for example "review my notes against these
checks"); it asks you which files, what to check and how strict, then runs `fresheyes add-kind`, which checks the new
kind before keeping it. After that, `review <file>` on a matching file uses your checks.

**Everything else** is set in `~/.claude/fresheyes/settings.json` (yours) or `<project>/.claude/fresheyes/settings.json`
(the project's, which may only add to a review). A model or effort set there beats the defaults below and is still
capped by the two limits. A value you set on the hub before v0.4.1 for a setting no longer there is still read.

| Key | What it does | Default |
|---|---|---|
| `steps.<step>.model`, `.effort` | model and effort per step: `discovery` (the reviewers; also per perspective under `perspectives`), `fixer`, `fix_checker`, `break_checker`, `cause_finder`, `synthesizer` (groups findings by cause, with `pilot_causes`), `cause_checker` (checks one cause's fix, with `pilot_causes`) | opus, medium; the fixer and `cause_checker` sonnet, medium |
| `levels.<level>` | each level's `round_cap` (rounds per cycle) and `effort_shift` (light one step lower, strong one higher, never above high) | light 2 and -1, medium 3 and 0, strong 3 and +1 |
| `default_level` | the level when the agent gives none and the kind sets none | `medium` |
| `level_rules` | minimum levels by paths or words ("anything under `auth/` is strong") | none |
| `kinds.<kind>.<key>` | overrides one key of a kind; `deny_paths`: files never copied into a reviewer's folder | the kind file |
| `fixer` | who makes the fixes: `fresh` (a fresh session) or `author` (the author's own session) | `fresh` |
| `fixer_growth` | the most the fixer's copy may grow in one round, as a share of its lines | 0.1 |
| `deadline_s`, `max_turns`, `retries` | per reviewer process: seconds before it is stopped, its most turns, restarts after a failure | 300, 20, 1 |
| `max_runs` | most reviewer processes in one round | 9 |
| `parallel` | processes running at once | 3 |
| `max_findings` | findings kept per process (its most severe) | 10 |
| `break_context_lines` | lines around each change the break checker sees | 10 |
| `repeat_limit` | failed repairs of one finding before a cause finder runs | 2 |
| `cycle_cap` | cycles in a row without a pass before you are asked | 2 |
| `incomplete_limit` | incomplete runs of one round before you are asked | 2 |
| `rewrite_share` | share of lines changed that makes a rewrite | 0.5 |
| `person_timeout_days` | days a review waits for you before it closes | 7 |
| `pilot_causes` | the v0.5 pilot: a synthesizer groups round 1's findings by cause, the fresh fixer fixes one cause at a time with checks after each, and `fresheyes recheck` checks hand fixes; `false` runs v0.4.1's way | `true` |
| `test_command` | with `pilot_causes`, a command run after each cause's fix in a throwaway copy of the project; a non-zero exit is a break. Set it in your own `~/.claude/fresheyes/settings.json` (a project layer may not set it) | none |
| `money_limit_usd` | with `pilot_causes`, the most one review may spend, by level; at the limit it stops before the next step and waits for you (`money_limit`), keeping all it did; raise the limit and run review again to go on | light 1, medium 5, strong 12 |
| `test_timeout_s` | seconds before the test command counts as "could not test" | 600 |
| `test_paths` | the test command's own files (globs, plus any project file named in the command); a fix that edits one is refused | `tests/**`, `test/**`, `**/test_*`, `**/*_test.*`, `**/*.test.*`, `**/conftest.py` |
| `request_before` | your messages kept from before the work was first touched | 12 |
| `request_messages` | most of your messages read, when the work was touched in the chat | 30 |
| `request_messages_no_anchor` | your messages read when it was not | 12 |
| `request_chars` | most characters kept of one message | 4000 |
| `request_short_words` | messages this short or shorter are left out ("ok", "go on") | 3 |
| `guide` | add the short fresheyes guide to every session | `true` |
| `ask_on_subagent` | a subagent task that sounds like a review: `ask`, `note` (log only) or `off` | `ask` |
| `review_words` | the words that make a subagent task sound like a review | review, audit, critique… (`defaults/settings.json`) |
| `learn_step` | after a review that fixed something, ask which skill made the work: `ask`, `note`, `off` | `ask` |
| `report_every_days` | days between weekly reports | 7 |
| `missed_window_days` | how far back a later finding on an unchanged line counts as missed | 14 |
| `secret_patterns` | patterns masked in reports and the log | keys, tokens, passwords (`defaults/settings.json`) |
| `model_command` | the command that starts a process (tests point it at a fake model); only the defaults and you may set it | `claude -p --output-format json` |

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
