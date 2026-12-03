# fresheyes v0.3: every finding improves the skill that caused it

**Status: Agreed (2026-12-03)** · Owner: the owner · Last checked: 2026-12-03

**For:** the owner, who agrees this design before anything is built, and the builder of v0.3
**What:** the approach and the key choices for v0.3; formats, settings and tests go in spec.md once this is agreed
**Why:** today a review fixes the work, but the skill that made the mistake keeps it, so the same mistake comes back

## Context and scope

fresheyes v0.2 ([../v0.2/design.md](../v0.2/design.md)) is the default review for any work. It sets the pass bar first,
finds problems once with fresh reviewers, has a fresh fixer fix them, and hands what is left to the person.

Anthropic's skills talk and its "Skill authoring best practices" page describe how a skill gets better with use: a
fresh Claude uses the skill, someone notices where it goes wrong, the fix goes into the skill itself, and the case
becomes a test. fresheyes already does the noticing. It does not do the rest.

A live test on 2026-12-03 showed the gap. A practice skill wrote a commit message without the owner's "Tested:" line.
fresheyes found it (2 blocking findings), its fixer fixed the message, the review passed, and the agent said done. The
skill file was never touched, so the next message would repeat the mistake. A line in the owner's `CLAUDE.md` asking
agents to fix the skill after a mistake did not make the agent count a review finding as the skill's mistake.

The owner, 2026-12-03:

> "By default, have this behavior in the fresh size itself… make all this system into the fresh age so that it
> checks all these things when you install it."
> "The freshness size ensures that you have the clot score skills installed, the plug-in, whatever has to be
> installed. If not installed, it tells the clot to install those things."

(Speech-to-text: "fresh size" and "fresh age" are fresheyes; "clot score skills" is Claude's skill-creator.)

**Assumptions:**

* The agent that ran the review knows which skill, plugin, character or rule file it followed to make the work; a
  separate process does not, because it never saw the session.
* Claude Code's plugin `dependencies` field installs and enables a declared dependency when the plugin is installed,
  and a cross-marketplace dependency needs `allowCrossMarketplaceDependenciesOn` in fresheyes's `marketplace.json`
  (code.claude.com/docs/en/plugins/dependencies, read 2026-12-03).
* `claude plugin eval` reads cases from `evals/<case>/prompt.md` with `graders/*.md`, and runs a no-plugin
  baseline (checked on this machine, Claude Code 2.1.335).
* Skill files are protected: the agent's edit to a skill waits for the person's allow.

## Goals and non-goals

**Goals**

1. Installing fresheyes installs what the loop needs: Anthropic's `skill-creator` comes as a declared dependency.
2. When a review ends, the agent is asked, at that moment, which skill or rule made the work; if one did, it fixes that
   file and adds the case as a test.
3. Every ended review gets an answer (a source fixed, or none), recorded in the log, so nothing is skipped silently.
4. The weekly report counts how many findings fixed their source, so the owner can see whether skills improve.

**Non-goals**

* **fresheyes editing skills itself.** The agent edits, with the person's allow; a reviewer stays read-only.
* **Running the tests after each fix.** A test run is about 18 full Claude runs per plugin; tests run at release.
* **Guessing the source with a model.** The agent that made the work knows it; a guess would cost a model call.
* **Corrections the person types in a chat.** fresheyes never sees them; the `CLAUDE.md` line keeps that part.

## The picture

```
 install fresheyes ──► Claude Code installs skill-creator too (plugin.json "dependencies")
                       │ missing or disabled later → Claude Code refuses to load fresheyes and names it

 session start ──► guide (hook_session_start, code) adds one rule:
                   "a finding on work made with a skill is that skill's mistake too"
                   reads: defaults/guide.md · writes: nothing new

 review ends (passed or handed to the person)            ── code: controller / cli
   input:  the cycle's fixed findings
   output: a "Learn from it" step printed with the result:
           "These findings were fixed in the work. Did a skill, plugin, character or rule file make it?
            yes → fix that file, add the case to its evals/, then: fresheyes learned <id> --source <file>
            no  → fresheyes learned <id> --none --why '...'"
   writes: cycle state "learn": "waiting"

 agent answers ──► fresheyes learned <id> …              ── model decides, code records
   writes: cycle state "learn": "source" | "none" · log event "learned" (id, source, test, findings)

 turn ends with an answer missing ──► hook_stop reminds once (never twice)   ── code
   reads:  this session's ended cycles whose "learn" is "waiting" (index lookup, not every target)

 weekly report ──► new count: fixed findings whose source was fixed / all fixed findings   ── code
   reads: the month's log files · rule in report-rules.json: below 0.5 → read the "none" answers
```

At 10,000 targets: the stop-hook reminder reads only the current session's waiting cycles from the index, so its cost
does not grow with the number of targets; the weekly report reads the log once a week, as v0.2 already does.

## The parts

1. **Dependency.** `plugin.json` gets `"dependencies": [{"name": "skill-creator", "marketplace":
   "claude-plugins-official"}]`, and `marketplace.json` allows that marketplace. Claude Code itself installs it and
   refuses to load fresheyes without it, with a message naming it; fresheyes adds no check of its own.
2. **Guide.** One rule added to `defaults/guide.md`, in the guide's existing style.
3. **The "Learn from it" step.** Printed by the code that already prints a review's end, for `passed` and for a cycle
   handed to the person; not printed when no finding was fixed.
4. **`fresheyes learned`.** One new CLI command: `learned <id> --source <file> [--test <path>]` or `learned <id>
   --none --why "..."`. It records the answer; it checks that `--source` and `--test` exist, nothing more.
5. **Stop-hook reminder.** `hook_stop.py` adds one line when this session has an ended cycle still waiting for its
   answer; the same cycle is never reminded twice. A setting `learn_step` (`ask` default, `note`, `off`) controls
   it, like v0.2's `ask_on_subagent`.
6. **Weekly count.** `weekly.py` adds the share of fixed findings whose source was fixed; one row in
   `defaults/report-rules.json`.

## Alternatives considered

| Option | Why not |
|---|---|
| Keep it as a line in the owner's `CLAUDE.md` | tested 2026-12-03: the agent fixed the work, not the skill; other users never get the line |
| fresheyes finds the source itself from the session transcript | couples fresheyes to Claude Code's transcript format and guesses; the agent already knows |
| fresheyes checks at every session start that skill-creator is installed | Claude Code's `dependencies` already does it, at install and on load |
| The fixer also fixes the skill | the fixer sees only the work, by design (fresh, read-only context); it cannot know the source |

## Done means

* **The live test, rerun:** the same practice-skill test as 2026-12-03, with the owner's `CLAUDE.md` line removed for
  the run. Done when the agent edits the skill (or asks to) and writes a case in `evals/`, in 3 of 3 fresh runs.
  Before: 0 of 1.
* **Install:** a clean profile installs fresheyes, and `claude plugin list` shows skill-creator installed and enabled.
* **Unit tests** for the step's text, `learned` (both forms, bad paths), the once-only reminder, and the weekly count;
  all existing 158 tests still pass.
* **Review:** the design, then the code, through fresheyes itself at level medium.

## Plan

1. Agree this design (the owner).
2. spec.md: exact texts, the state field, the log event, the setting, the report row.
3. Build in small pieces in that order: dependency, guide, step, `learned`, reminder, weekly count; tests with each.
4. The live test and the install test; then release v0.3.0.
5. Shorten the owner's `CLAUDE.md` line to cover only corrections typed in a chat.
