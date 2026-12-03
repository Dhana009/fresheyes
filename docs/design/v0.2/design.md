# fresheyes v0.2: the default review for any work

**Status: Agreed (2026-12-03)** · Owner: the owner · Last checked: 2026-12-03

**For:** the builder of v0.2, and anyone who asks why fresheyes v0.2 works the way it does
**What:** the approach and the key choices for v0.2; the formats, settings and tests are in [spec.md](spec.md)
**Why:** v0.1 reviews only files of a known kind and only when someone calls it, so agents still review their own way

## Context and scope

fresheyes v0.1 ([../design.md](../design.md)) is a review loop. It sets the pass bar first, finds problems once with fresh
`claude -p` reviewers, and has a fresh fixer make the fixes. After that it asks only "is it fixed?" and "did the fix
break anything?", and after three rounds it hands what is left to the person. It reviews one file of a known kind (the
shipped kind is requirements lists). It runs when an agent calls it, or at turn end for a changed file of that kind.

Most reviews are started by agents, not people. Before starting a review, an agent usually starts a subagent and
asks it to "review", "check" or "verify" the work, and fresheyes is not part of that. The owner, 2026-12-03:

> "When the agent is supposed to review some work… this becomes the default system."
> "It can be any kind of review… anything the agent is about to review."
> "You can have light, medium, strong… some tasks don't need that much… the agent can pick… or confirm with the user."
> "Don't make hard couplings."
> "We should be able to measure whether this system is actually working or not… once in a week, we can sit with it."

The research behind the choices is `knowledge/research/review-depth-and-when-to-review.md`. It says depth should follow
risk and not size, uncertainty means a deeper review, and a separate fresh checker beats the agent checking itself.
Nobody we found detects "this is a review" from the agent's own words, and a skill description alone reached 0 of 3
agents in our own count.

**Assumptions:**

* Reviews are started by agents far more often than by people, and usually through a subagent.
* A Claude Code PreToolUse hook on the `Agent` tool sees the subagent's `prompt` and `description`, and a deny with
  a reason reaches the calling agent as text it reads. Phase 1 tests this.
* `claude -p --output-format json` reports each run's cost (`total_cost_usd`). Phase 3 tests this.
* The work to review is one or more files inside the project. Anything else, such as test output or a screenshot, is
  first saved there by the agent.
* One person per machine reads the weekly report; the log stays on that machine.

## Goals and non-goals

**Goals**

1. Any work can be reviewed: one or more files of any type, with what was asked, and checks the agent may add.
2. The review has three levels, light, medium and strong. The agent picks one by risk, the settings can fix a minimum,
   and the person can be asked to confirm.
3. An agent knows fresheyes is the way to review: a short guide in its instructions, and one question when it starts a
   subagent that sounds like a review.
4. Whether it works can be measured: what each review cost, what it found, and whether its level was right. A weekly
   report says what to change.
5. Nothing new is coupled: the guide, the ask and the log live inside fresheyes, and without plugboard only the hub tab
   is missing.

**Non-goals**

* **Blocking an agent that reviews its own way.** The ask comes once per subagent task and never twice, because a block
  that cannot be passed would stop work that is not a review.
* **Reviewing work outside the project folder, or live things such as a running app.** The reviewers read copies of
  files only, and that is what keeps them fresh and read-only.
* **Choosing the level automatically with a model.** One classifier call per review would cost more than it saves at
  this scale. The agent applies the guide's rule, and the log shows whether it chose well.
* **Sending the measurements anywhere.** They stay on the machine, and the report is a local file.

## The design

### Overview

```
 agent ─ guide in its instructions (SessionStart)
   │
   ├─ starts a subagent whose task sounds like a review ─► PreToolUse(Agent): asks once ─► the agent decides
   │
   └─ fresheyes review --work <files…> --ask "<what was asked>" --level <level> --why "<risk>"
          │ level: the agent's, raised to any minimum the settings fix; or confirmed by the person
          ▼
      the v0.1 loop, over several files: pass bar → find once → mark → fresh fixer → fixed? broke? → cap → person
          │
          ▼
      log line per ask and per finished cycle (~/.claude/fresheyes/log-<month>.jsonl)
          ├─► weekly report (local file) + hub notice, at the first session start after 7 days
          └─► hub tab: the latest reviews and this week's counts
```

### 1. Any work: a review of several files, with a general kind

A review now covers a set of files and has an id: its `--name`, else a short hash of the sorted paths. The v0.1 form
`review <file>` still works for a file a kind's `paths` match. A new shipped kind, `any`, matches no path. It is
used when the agent names the work with `--work`, and its perspectives fit any work:

* `quick`: one item each for asked, wrong, missing and harm, for the light level.
* `asked`: does the work do what was asked, stay inside it, and avoid what was ruled out.
* `correct`: is anything wrong, false, broken or inconsistent, and is anything needed missing.
* `harm`: could it hurt someone's data, money, security or safety, or do something that cannot be undone.

The agent's `--check` lines become one more perspective, `own`, at every level.

**Trade-off:** general perspectives catch less than ones written for a kind of work, but they need no setup. Kinds stay
for work that comes back often: a project or plugin adds a kind with its own perspectives, as in v0.1.

When the work holds a file that is not text, the review's fixer is the author, because a fresh fixer edits text copies
only.

### 2. Three levels, picked by risk

| Level | Reviewers | Rounds | Effort |
|---|---|---|---|
| light | the kind's light perspectives, 1 run | 2 | one step lower than the settings |
| medium | the kind's medium perspectives, 1 run | 3 | as the settings |
| strong | the kind's strong perspectives, 2 runs each | 3 | one step higher, never above `high` |

The levels replace v0.1's size rows and the `runs_per_perspective` setting, because the research found size a poor
guide to how hard a review is. A kind lists its perspectives for each level, so the requirements kind keeps its own.

**Who picks:** the agent, by the guide's rule. Pick by how far a mistake would spread, how long the work will live, and
who relies on it. Unsure means one level up. The agent says why in `--why`.
`level_rules` in the settings fix a minimum by paths or words, for example "anything under `auth/` is strong". A level
below the minimum is raised and the output says so. With `confirm_level` set to `person`, a new cycle waits for the
person to type `fresheyes rule <id> cycle level <level>`.

**Trade-off:** the agent's judgment can be wrong, and the research warns that judgment collapses under pressure. The
fixed minimums cover the cases that matter most, and the log counts the levels that were too high or too low (part 4).

### 3. How the agent knows

* **The guide:** `defaults/guide.md`, at most 40 lines, added to the session's context by the SessionStart hook that
  already runs. It says what fresheyes is, when to use it (any time the agent would review, check or verify work, or
  start a reviewer), the command, the level rule, and the marking rules. Setting `guide`.
* **The ask:** a PreToolUse hook on `Agent` reads the subagent's task. When it holds one of `review_words` and this
  task was not asked about before in this session, the hook denies the start once. Its reason is the ask: "This looks
  like a review. fresheyes is the review system here: … If it is not a review, start the same subagent again and it
  goes through." The same task again passes. Setting `ask_on_subagent`: `ask`, `note` (let it start, log only) or
  `off`.

**Trade-off:** one deny costs the agent one extra call when the task was not a review. In exchange, the question comes
at the one moment the agent is about to review its own way. The log counts the asks that were not reviews, so
`review_words` can be narrowed.

### 4. Measuring it

Every ask and every finished cycle appends one line to `~/.claude/fresheyes/log-<YYYY-MM>.jsonl`: the level and who
set it, why, what started the review, the rounds, how it ended, the findings by severity, the contests and overrules,
the processes, the time and the cost. From these lines alone, code counts three things per level:

* **Over-picked:** a strong review whose round 1 found no Blocker or Major.
* **Missed:** a later review of the same files, within `missed_window_days`, found a Blocker or Major on a line the
  earlier passed review had seen unchanged.
* **Noisy:** the share of findings the person overruled.

The person may type `fresheyes worth <id> yes|too_much|too_little` after any review. It is asked once, in the wait
line, never required.

**Weekly report:** at the first session start after `report_every_days`, code writes
`~/.claude/fresheyes/reports/<date>.md` and sends one hub notice. Each number is printed beside its decision rule from
`defaults/report-rules.json`, for example "over-picked strong above 60%: lower strong's runs or tighten `level_rules`".
Cost, problems caught, time and the person's load stand side by side, so lowering one cannot quietly raise another.

**Trade-off:** "missed" sees only problems a later fresheyes review finds, not ones found some other way. It
undercounts. So the report prints each level's missed count with how many of its reviews were looked at again,
and the person's `too_little` answers beside it.

### 5. The hub

`hub.ts` registers a fresheyes tab through plugboard's `registerTab` showing the latest 20 reviews (id, level, who
set it, how it ended, cost) and this week's counts. Without plugboard, `fresheyes status --stats` prints the same.

## Alternatives considered

* **A skill only:** no hook and nothing in the session's context. It lost because a skill description reached 0 of 3
  agents in our count, and Anthropic's post names this exact failure ("the skill's description… isn't pulling the
  check in").
* **Rewriting the subagent into a fresheyes review:** the hook would replace the task. It lost because it couples
  fresheyes to every subagent, and it would silently change tasks that are not reviews.
* **A model that decides "is this a review?" and picks the level:** more accurate than a word list, but every subagent
  start would wait for and pay for a model call. It may come later if the log shows the word list asking wrongly too
  often.
* **Keeping the size rows beside the levels:** two ways to set depth would mean two places to look when a review costs
  too much. Size lost on the research.
* **Sending the log to the hub as its store:** couples the measurements to plugboard. The log stays fresheyes' own file,
  and the hub only reads it.

## Cross-cutting concerns

* **Security:** the reviewers stay as in v0.1: fresh, read-only, inside a run folder with deny rules, self-checked per
  `claude` version. A review of several files copies only the named files. The hook on `Agent` reads the subagent's
  task text and never stores it: the log keeps a hash and the matched words.
* **Privacy:** the log holds paths, numbers and the agent's `--why` words, never file contents. It stays on the
  machine, and `secret_patterns` are masked in `--why`, in the report and in the chat line.
* **Observability:** this is goal 4: the log, the weekly report, the hub tab and `status --stats`. A hook that fails
  writes one line to `~/.claude/fresheyes/errors.log` and never blocks the agent's work.
