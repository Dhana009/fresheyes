# fresheyes: a review that ends

**Status: Draft (cycle 1)** · Owner: the owner · Last checked: 2026-12-02

## Context and scope

The owner asked for one standard way to review any piece of work, built on Google's Elephant-Goldfish model, as a plugin anyone
can install, set up their own way and build on: "this is not a review agent, this is the review… if you have done some
work and you want to get it reviewed, and we make sure it gets reviewed in the right direction". His asks (A1–A12) and
every decision he made in chat are in [decisions.md](decisions.md); each goal below names the asks it answers.
He named the plugin fresheyes on 2026-12-02.

The first design of this plugin was reviewed three times by five fresh reviewers and never converged: 29 findings, then
23 new, then 25 new (rounds 1, 2 and 3; the reports are summarised in [the review-plugin rounds](../../knowledge/references/study-notes/review-plugin-rounds.md)). The owner named that as the real problem to solve: "Each round
fixes some and adds some more. That is the actual problem". It is his problem P-053, "Review rounds never end", which
the field shares (row P-053 of the owner's agent-failures research, not shipped).
Research into why it happens and what works is in [why review rounds never end](../../knowledge/research/why-review-rounds-never-end.md);
this design is built on its findings, and the loop below is the one the owner agreed after the flat-handover example ("got it
clear"; decisions.md, Decisions), with one change, the number of runs per perspective, stated under "How many reviewers".

**Names used here**

* **Elephant-Goldfish model (EGM):** Google's open-source Claude Code plugin
  ([repository](https://github.com/google/elephant-goldfish-model)): the "elephant" is the long session that wrote the
  work; "goldfish" are fresh reviewers with no chat history, each with one perspective; a synthesizer merges their
  findings into one report.
* **truescribe:** The owner's published plugin that holds documents to a standard ([repository](https://github.com/Dhana009/truescribe));
  facts about it are reported, source outside this project: its `plugin/truescribe/` code and `docs/decisions/`.
* **The knowledge bank:** The owner's bank of one-idea pages in Unfold's format (Unfold is the owner's plugin for such banks). Its new
  topic "Reviewing work" holds the thirteen pages this design rests on (twelve ideas and one case, `three-review-rounds`, plus its `index.md`), each with its sources; fresheyes ships a copy in `knowledge/reviewing-work/`.
* **A perspective:** one kind of check with its own checklist, such as "is it what was asked" (intent).
* **A finding:** one problem a reviewer reports, tied to one checklist item, with its evidence.
* **A cycle:** one review of one version of the work, from setting the pass bar to passed or handed to the person.
* **The person:** whoever owns the work and decides; for the owner's work, the owner.
* **The author:** the session that wrote the work; it marks each finding fix or contest, sees each change, and runs
  fresheyes through `/fresheyes` or `bin/fresheyes`.
* **The fixer:** a fresh process that code starts to make the fixes marked "fix" (step 2).
* **A target:** one file under review; each file a kind's paths match is its own target (v1 never reviews several files
  as one).
* **A round:** one step of reviewer processes: round 1 discovers, each later round checks fixes.
* **A gate:** who starts a kind's review: the author (`on_request`; with `auto_review` on, also a hook when a turn ends)
  or the plugin that registered the kind (`plugin`).
* **The flat-handover example:** the example the owner agreed the loop with, told under "Overview: the loop".
* **Other names:** EARS is the Easy Approach to Requirements Syntax (requirement lines that say "shall"); MAST is the
  Multi-Agent System failure Taxonomy (Cemri et al. 2025); Zhao 2026 is the study of failed repairs behind the knowledge
  page `failed-repair-to-cause`; CL is Google's word for a change under review; P-053 is a row in the owner's register of agent
  problems; safe mode is `claude --safe-mode`, which leaves out the person's CLAUDE.md, plugins, hooks and MCP servers.

**How others use it.** Install fresheyes as a Claude Code plugin. When a piece of work is ready, run one command,
`/fresheyes review <file> [--request FILE]` (the request file says what the work was asked to do), or just work: with
`auto_review` on (the default), a changed file of a known kind is reviewed when the turn ends. The chat shows one line
(passed, findings to mark "fix" or "contest" with `fresheyes decide`, or "waits for you") and a report with the request
first; each later `review` runs the next step until the cycle passes or reaches the person, who rules by typing
`fresheyes rule …`. Settings are `settings.json` files (spec.md, Settings); with plugboard installed the simple ones are
switches on its hub ("Plugging into plugboard"). The scope (spec.md, "The processes code starts" and Settings):

| Who | May read | May change |
|---|---|---|
| Reviewers, checkers, cause finder | only copies of the one file under review (the break checker: only the changed lines; the cause finder: also each try's copy), the request on their card, the knowledge pages their card names | nothing |
| The fixer | the same copy and the findings marked "fix" | only that copy, within its size budget (step 2); code alone writes it back |
| The person, in settings | | which files are which kind (`paths`), `deny_paths` (files never copied for any reviewer), how strict (`pass_blocking`, the size rows) |

What is built: the fresheyes Claude Code plugin: a controller program (code) that runs the loop and starts every
reviewer as its own fresh process, files that say what each kind of work is checked for, and the knowledge pages. The
exact formats, settings, command line and files are in [spec.md](spec.md).

**Assumptions:**

* A reviewer started as a separate `claude -p` process in safe mode carries none of the author's chat or CLAUDE.md
  (reported: truescribe decision 0005, whose hidden-marker test covered the person's CLAUDE.md). That plugins and hooks
  stay out too comes from Claude Code's docs as read for that decision (version 2.1.332); fresheyes' self-check tests a
  CLAUDE.md and a user hook before its first review (spec.md), and for plugins the docs are the only source.
* `claude -p` accepts `--effort` and `--settings`. Not yet checked: truescribe's command uses neither, and the evidence
  in decisions.md A12 is about the Agent tool. The self-check tests both, and fresheyes refuses to review until it passes.
* Reviewer runs do not give the same answer twice: model code reviews vary between runs even at
  temperature zero (Klishevich et al. 2025, 70 commits, each prompt run five times;
  [excerpt](../../knowledge/research/sources/klishevich-2025-determinism-code-review-excerpt.md)).
  That each run finds a partly different part of the problems rests on the pooled-runs figures in the research, which
  are secondhand.
* A fix can break what was right: in one study of C++ programs, correct programs sent back for fixing with small
  search/replace edits were broken 29.3% (Gemini 2.5 Flash-Lite) and 42.4% (Qwen2.5-7B) of the time, and 9.9% to 16.5%
  with whole-file edits (Wang-Lin, Isopoussu and Mahon 2026, in the research above); no figure for documents was found.
* The Python program can read the plugin's `userConfig` values (the hub's switches): hooks get them as
  `CLAUDE_PLUGIN_OPTION_<NAME>` (reported: unfold's `hooks/search_on_prompt.py`), but whether `bin/fresheyes`, run by
  the session, does is not checked. Phase 1 checks it; if not, the SessionStart hook copies them into `~/.claude/fresheyes/userconfig.json`, read as the hub's layer, never as the user's own settings.

## Goals and non-goals

**Goals**

* G1 (A1, A8, A9). Review any work by its kind, with the perspectives and the pass bar of that kind; every kind includes
  the intent perspective ("are you going towards intended goal").
* G2 (P-053; the owner's loop decision of 2026-12-02, decisions.md). A cycle ends: in passed, or with the person, within three
  rounds; a target whose last two cycles ended without a pass goes to the person before a third starts.
* G3 (A7). A fix that fails twice goes to a fresh cause finder, whose proposal goes to the next fixer (a fresh one, or the author
  through the command output with `fixer` `author`) and to the person.
* G4 (A2, A5). Every check is done by fresh eyes: a reviewer never sees the author's chat or reasoning, and the author
  never checks its own fix. By default the author does not make the fix either: a fresh fixer does (step 2).
* G5 (A4, A6, A12). Each user sets kinds, perspectives, model and effort, read scope and limits; the defaults cover
  every low-level choice; a project or another plugin can only add to a review, never loosen it (spec.md, Settings).
* G6 (A3, A10). One front door and documented formats, so other plugins, truescribe first, use it and add their own
  kinds; what was taken from claude-mods' review mods is under "Kinds, perspectives and the knowledge".
* G7. Reviewers start when the work is ready, as many as its size calls for (the owner's decision).
* G8. Every rule of the loop (steps 0 to 5) rests on a knowledge page with its sources, shipped inside the plugin (the owner's
  decision). The engineering around the loop (process counts, locks, settings, timeouts, the rewrite share) is this
  design's own choice and rests on no page.

**Non-goals**

* Fixing anything that is not on the list. The fixer (step 2) fixes only the findings the author marked "fix"; anything
  else waits for a review.
* Finding every problem. Repeated runs keep finding different subsets; fresheyes aims for the problems that matter
  against the pass bar, once, and notes the rest.
* Stopping a session that sets out to defeat its own review. Only checks outside the agent's reach truly hold; fresheyes
  stops accidents and shortcuts and records what it cannot stop (the agent-failures research, C4.3).
* Gating merges of code branches. The owner's earlier review-agent plugin did that (reported; source outside this project, not public) and he dropped it (decisions.md, A11).

## The design

### Overview: the loop

```
 0  SET THE PASS BAR     which checklist items, which severities block ─────────── fixed for the cycle
 1  FIND ONCE, WIDELY    each perspective runs in fresh processes, merged by code ─▶ ONE FROZEN LIST
 2  A FRESH FIXER FIXES  the items the author marked "fix"; a copy of the work is kept every round
 3  CHECK THE FIXES      fresh process per fixed finding:  "is it fixed?"
                         fresh process on the changed text: "did the fix break anything?"
                         a new find on untouched text is one line in the report, never blocking
 4  A FIX FAILS TWICE ─▶ fresh cause finder: "which assumption makes this fix fail?" ─▶ next fixer and the person
 5  ROUND 3 ENDS       ─▶ the person: step back and reconsider (with any cause found)
    NEW WORK, REWRITES ─▶ a new cycle at 0;  a second cycle in a row without a pass ─▶ the person
```

In the words of the example the owner agreed: inspect the flat once, properly, with three inspectors; then visit only to ask
"is the tap fixed?" and "did fixing the tap scratch the wall?". Our first design did the opposite: a new full
inspection every round, of a document rewritten every round, and the list never ended.

### 0. The pass bar comes first

Before any reviewer starts, the kind's pass bar is fixed for the cycle: the checklist items that apply and the lowest
severity that blocks (default Major; Nits never block). It does not change during the cycle, so a later round cannot
judge against a fuller standard. The items are the checklists of the perspectives the size row picks; the settings are
read once, when the cycle starts, and a change waits for the next cycle. Blocker, Major and Nit are defined per kind:
the kind file carries its own definitions, the defaults live in one shared file (spec.md, Formats), and every card
carries its kind's. A design-type kind counts a case the document leaves unwritten as a test for the build, not a Major:
a design gives the approach and the key decisions, and Ubl calls the rest an "implementation manual" (truescribe's
design-doc skill); counted as Major, such cases gave 10 to 14 new findings per round in this design's own review
([causes](review/causes.md), cause 1). Why a fixed bar: Google approves a change once it "definitely improves the overall code health…
even if the CL isn't perfect" (knowledge page `pass-bar-first`). Trade-off: a real problem outside the bar waits for
the next cycle, in exchange for a cycle that can end.

### 1. Find once, widely

Round 1 is the only open discovery. Each perspective runs in one to three fresh processes over the whole work (by size, see
below), and code merges their answers into one list: it checks each finding's item and evidence, removes duplicates and
sorts by severity. The list is frozen for the cycle. Why: one run finds part of the problems, and runs differ; Cursor's
reviewer ran eight passes, each with the diff in a different order, and "Bugs flagged by only one pass were dropped; a
validator model checked for false positives" ([excerpt](../../knowledge/research/sources/cursor-building-bugbot-excerpt.md); knowledge page `find-once-widely`).
fresheyes does not vote: with one to three runs per perspective a vote drops most findings, and the research notes that
"Real but rare problems found by one pass get dropped". It keeps the union, checks each finding's evidence in code, and
leaves the rest to contests; the cost is that one-off false findings reach the list (in one benchmark, 80 of 161
unmatched findings appeared in only 1 of 5 runs, secondhand; see Risks). "Frozen" means no new discovery on text the
fixes did not touch; problems the fixes create join the list (step 3). How
much each extra run adds has no confirmed figure yet (the 75% and 86% figures in the research could not be traced to
their paper), so the number of runs is a setting. Trade-off: round 1 costs several runs, in exchange for later rounds that are small.

### 2. A fresh fixer fixes the list, and a copy of each round is kept

The author marks each finding on the frozen list "fix" or "contest". By default code then starts a **fresh fixer**: a
separate process with the five-label card, the findings marked "fix" and a copy of the work, which may edit only that
copy; code writes the result back. Each round's copy is the target as it is when `review` runs; if the target moved
while the fixer ran, the fixer's copy is discarded and the round is incomplete; so is a copy over the fixer's size
budget (its card's Stop: at most `fixer_growth`, default 10%, more lines than the round's copy). The author and the
person see each change in the report. Why: the owner reported that "resuming the existing session and asking it to fix" was
"the problem we have to solve", and the research rule is "never resume the writer's session to review or self-fix" (why
review rounds never end, section 3, item 6). The knowledge page `repair-in-a-fresh-session` allows the writer to fix
("The fix itself may be made by the writer, but its check is fresh"), so the author's own session fixing stays as a
setting (`fixer`: `author`), off by default. The owner chose this on 2026-12-03 (decisions.md, Decisions: "Yeah, take your
recommendations"). Trade-off: the fixer lacks the author's reasons, which is why the author still decides fix or
contest. The size budget is there because fixes add new ground that the next round must review (knowledge page
`fixes-add-surface`): in this design's own cycle 1 the first fix round grew spec.md from 183 to 370 lines and most of
round 2's 14 new findings sat in the added text; the next fix round, held to no growth, shrank both files and new
findings fell to 10 ([r2](review/r2-results.md), [r3](review/r3-results.md)). The
default is 10%, not 0, because fixing a "missing" finding must add lines; the number is this design's own. Trade-off: a
fix needing more room makes the round incomplete, and after `incomplete_limit` the person may grant the cycle
more room or close it (spec.md, Rulings).

A contest goes to the person,
never back to a reviewer, because a judge gives way to a rebuttal even when the rebuttal is wrong (knowledge page
`contests-go-to-the-person`). The controller keeps a copy of the work at every round, so the next step can see exactly
what changed and a fix-and-break cycle shows. A change during a cycle that is not a fix of a listed finding, a whole
rewrite included, ends the cycle and starts a new one at step 0, because it is new work and new surface, which only a
discovery covers and the break check does not (our design grew 75% in one rewrite, and 13 of round 4's findings in this
design's own review sat in 60 lines added mid-review; knowledge page `fixes-add-surface`; [causes](review/causes.md), cause 2).
Code tells new work from a fix by one rule (spec.md, States).
A rewrite is measured each round against the previous round's copy, so spreading one over rounds gains nothing; the
new cycle starts with a full discovery and carries nothing, and so that rewrites do not become the new endless loop, a
target whose last two cycles ended without a pass goes to the person before a third starts (`cycle_cap`, this design's own number). A contest sets only
its finding aside: the others keep moving, and the person rules on contests when nothing else is left or at the cap.

### 3. Check the fixes; do not discover again

After the fixes, two narrow questions, each asked of a fresh process:

* **"Is it fixed?"** Small checks of the findings marked "fix", grouped so a round starts at most `max_runs`
  processes. Each sees its findings and the whole work before and after the fix (the two round copies), and answers
  fixed or not fixed with evidence; a finding found fixed is not checked again. Why only this: after a fix, the first thing that can go wrong is
  that it did not work (knowledge page `is-it-fixed`).
* **"Did the fix break anything?"** One check per round, of the changed lines with a few lines around each change. It
  does not see the old list, so it cannot just repeat it, and code drops anything it reports that duplicates an open
  finding. Why: the second thing that can go wrong is that the fix broke something; fixes broke correct C++ programs
  29.3% to 42.4% of the time with small search/replace edits (knowledge page `did-the-fix-break-anything`).

A finding at or above the pass bar that the break check finds on a changed line is a **change finding**: the fix created it, so it gets an id
and joins the list like a round-1 finding. Anything else it reports, such as something new on text nobody touched, is a
**late find**: one line in the report, never blocking and never carried; no cycle carries anything to the next, and a
cycle after one that did not pass starts with a full discovery. The knowledge page's one exit, "unless it is a Blocker
with evidence a check can run", never applies, because fresheyes runs no checks of its own. Why: Anthropic found 59% of
what its reviewer kept flagging was code that was there from the first pass, and standards bodies note late comments
"for future consideration" (knowledge page `late-finds-noted`). Trade-off: a real late problem waits until the person
or a later review acts on it, so a cycle that passes with a late Blocker, or with intent "not judged", passes with a
warning: the report and the chat line say it first, and the person is notified (through the hub when installed).

### 4. A fix that fails twice goes back to its cause

A **failed repair** is a finding marked "fix" that the "is it fixed?" check says is not fixed after the fixer's (or, with
`fixer`: `author`, the author's) attempt. When one finding's
repair fails twice, a fresh cause finder runs in that same round: it gets the finding, both tries, what changed between
them and the work's stated assumptions, and answers which assumption makes the repair fail, with the evidence
it rests on. Its proposal goes on the next fixer's card (with `fixer`: `author`, in the command output) and into the person's report, and the finding's count
starts again; nobody has to write or approve an entry, so no state waits for one. With the defaults, a second failure
comes in the cap round: the cause finder still runs first, and its proposal goes to the person with the open findings
(spec.md, States). Why: repairing the wrong cause is the costliest failed recovery (39%
of wasted execution), good repairs are short (median 5 steps against 12), and past that an agent "should reconsider its
diagnosis rather than continue to repair" (Zhao 2026; knowledge page `failed-repair-to-cause`). This is the owner's rule
("instead of hitting the same wall again, it gets back to the cause") and truescribe's decision 0009 (reported); the
change is that a fresh process proposes the cause, because a model corrects an error shown as someone else's but fails on the same error
shown as its own (a "64.5% Self-Correction Blind Spot" across 14 open-source non-reasoning models, Tsui 2025, abstract;
knowledge page `repair-in-a-fresh-session`).

### 5. Three rounds, then the person

After three rounds in a cycle, fresheyes starts no fourth on its own: it hands the person the open findings, the contests
and the cause finders' proposals, with "step back and reconsider the approach". The person may close the cycle, overrule findings,
or grant one extra round, once per cycle. Why: Anthropic made four convergence changes together (a round cap that asks
the author to step back after three rounds, diff-only re-review after the first few passes, flagging the class of bug, no
repeated findings), and work needing five or more rounds fell from 8.9% to 1.5%; "the post does not split which change
did which" (a vendor's report; knowledge page `round-cap-step-back`).

### How many reviewers, and when they start

A cycle starts when the work is ready: the author runs `/fresheyes` or `bin/fresheyes review` (not `/review`, which
Claude Code already has built in, per the claude-mods report (the owner's, not shipped)),
or the plugin that registered the kind calls it (spec.md, "Gates"), or, with `auto_review` on (the default), a turn ends
having changed a file of a known kind: a background hook reviews it as truescribe does, with the same loop and cap, and
wakes the writer once per change, decision or ruling, when the author or the person must act or a pass carries a
warning (spec.md, Automatic review; the owner's decision of 2026-12-03, decisions.md). That hook has
1000 s, so a review it starts runs each step's processes all at once (spec.md, Gates). How many processes round 1 starts
depends on the size: each kind maps sizes to perspectives and runs per perspective, from one run of two perspectives for
a small change to three runs each for a large one. The size is the whole work in a target's first cycle, and only the
lines changed since the last passed copy after a pass, so a one-line edit after a pass starts one small cycle on that
change, not a full discovery; a cycle after one that did not pass is a full discovery again. Later rounds start at most
`max_runs` small checks: the fix checks, grouped, plus one break check. The owner: "you don't need to launch hundreds of people
for every single change… launching them should give you some value". The numbers are settings ([spec.md](spec.md)).

**A change to the agreed loop.** The owner's loop decision says "3 fresh runs per perspective"; his launch decision says how
many "depends on the amount of work" (both in decisions.md, Decisions). The defaults follow the second for small work (1 run
up to 40 lines, 2 up to 300, 3 above), so they depart from the first. The owner chose the size table on 2026-12-03 (decisions.md,
Decisions: "Yeah, take your recommendations"). The setting `runs_per_perspective` `always_3` (3 runs in every size row) restores the first exactly.

### Fresh eyes, kept fresh

Code, never a model, starts every reviewer, checker, cause finder and fixer as its own `claude -p` process in safe mode,
with read tools only (the fixer may also edit its copy of the target), a read scope, a JSON answer shape, its own model and effort, and a deadline after which code kills it.
Code builds the card each one receives: Goal, Done means, Touch only, Stop, and Their words: the request. Since v0.4 it
is the person's own messages in the chat, read by code from the session's transcript, starting a few messages before the
work was first touched (`docs/decisions/0002-request-from-the-persons-messages.md`); else a request file for runs with
no chat. The author's `--ask` and the work's own request section are never the request, because the one being reviewed
would then set the yardstick it is judged by; every request finding must quote the person's words, checked in code.
It is read once per cycle and shown first in the report and the chat line, so the person sees what the work was judged
against; with no request, the intent items are reported "not judged", a pass warning (step 3). Why: a reviewer misses more when the work is its own earlier
turn, and a second review in a fresh session found more than one in the same session (F1 28.6% against 21.7%; knowledge
pages `fresh-reviewers` and `repair-in-a-fresh-session`). This is the likely reason the owner's earlier attempt, resuming the author's session to fix and re-check, did not work
([decisions.md](decisions.md), Decisions); no record of that attempt itself was found. The exact command, taken from truescribe's, is in [spec.md](spec.md).

### What is locked, and what is not

* **Guarded against accidents:** a hook denies the author's session Write, Edit and shell commands that name
  fresheyes' folders, `.fresheyes/` and `~/.claude/fresheyes/`; a ruling is recorded only from a line typed as a prompt
  (a UserPromptSubmit hook; there is no ruling command); the kind comes from code; a project's or another plugin's
  settings can only add to a review; reviewers have no write tools; the fixer edits only its copy, and code alone
  writes it back.
* **Not locked:** a nested `claude -p` or another session, whose prompts the hook also sees as typed; a shell script
  that changes the state folder indirectly, or a command the hook's text match misses (blocks that check words are
  routed around, agent-failures research C4.2); the request file, which is whatever the caller names, used only when there is no chat (shown
  first so the person sees it); a plugin or script that writes into the person's chat as if typed (the reader trusts
  Claude Code's origin field); a "person" who is itself an agent; not running `/fresheyes` when `auto_review` is off, and `claude -p` runs, whose background hooks end with them.
  The report says "not reviewed" for such work.

### Kinds, perspectives and the knowledge

Each kind of work has its own file: which perspectives, the pass bar, its severity definitions, the size table, and where its assumptions are
written. The first version ships one kind, requirements lists, and the intent perspective every kind includes (A8);
`fresheyes check` refuses a kind without it. truescribe will add its own kinds through the same path any plugin uses
(G6), so the base plugin does not depend on one client. A requirements list is what the analyst writes: the analyst is the first character of
the owner's onsamepage plugin, where a character is Claude taking on one role for one phase of work (reported; source outside this project). Each character's work gets its own kind, so it can be reviewed its own way (the owner: "for every character, it is a different kind of review"). A
perspective is written in EGM's form: the role, rules and report shape are shared by all perspectives and written once;
each perspective adds what to look for, as a checklist with stable ids.

Every rule of the loop above names the knowledge page it rests on, so a user can read why fresheyes behaves as it does.
The plugin ships the whole knowledge by default, with nothing to switch on (the owner's decision, decisions.md 2026-12-03): the
topic's pages, the research behind them (what goes wrong when agents review, why review rounds never end) and the cases
of what was done (the review-plugin rounds and this design's own review, with its two causes), each with its sources, and
every step's card names the pages it rests on. For the public repository, personal names and paths are removed, and
each `/references/...` link points to the shipped copy or the source's public address: excerpts whose licence allows it
(CC BY, Apache, MIT, RFC) ship; protected ones ("all rights reserved", or no licence stated) are cited by address and short
quote only.

**From claude-mods (A10).** The owner found claude-mods' review mods "not complete enough". Of the 17 review-related mods
(the owner's claude-mods report, not shipped), fresheyes takes parallel-explore's merge rule "Never
invent a path or a line number" (code drops a finding whose quote is not in the work), pair-mode's snapshot per check
(a copy of the work every round) and autopilot's stop after repeated failed rounds (the round cap). It leaves
self-check's fork of the main conversation ("full context but is the same model"), review-agent's single reviewer, and
parallel-explore's merge of partial results at a deadline: here a missing run makes the round incomplete, so the frozen
list never lacks a perspective.

### Moving truescribe onto it

Not in this design. The owner's order is "1. We will build it. … 3. Move to the new one." (decisions.md, Decisions), so the move
gets its own design in truescribe's repository once fresheyes v1 works. v1 gives truescribe what any plugin gets,
`register` and the `plugin` gate, and spec.md phase 5 proves them with a stand-in plugin.

### Plugging into plugboard

fresheyes works alone. With plugboard installed (the owner's hub, built on Plagemes' claude-mods, MIT; reported, source outside this project: plugboard's `docs/PLUG_IN.md`) it says hello, and every field of its plugin.json `userConfig`
shows on the hub's Home as a switch, with no code beyond the hooks module below. Those fields are the simple settings: model and effort per step
(effort up to `high` only), `fixer`, `round_cap`, runs by size or always 3, `parallel`, and every other one-number or
one-word key, `auto_review` included; kinds, perspectives and lists stay in the settings files. When a cycle waits for the person or passes with a
warning, the hub notifies them, whichever path ran the review. fresheyes is Python, so a small TypeScript hooks module does the hub's part (spec.md, "On the hub").

## Alternatives considered

* **A fresh full review every round (what the first design did):** each round is complete on its own, but it re-samples
  the whole work, so new findings never stop; our three rounds found 29, then 23, then 25 new. It lost on G2.
* **Resume the author's session to fix and re-check:** cheapest, and the session knows the reasons, but a model fails on
  errors shown as its own that it corrects when shown as someone else's, and same-session review found less; the owner reports
  that an earlier attempt did not work ([decisions.md](decisions.md), Decisions). It lost on G4; the fixing moved
  to a fresh fixer too (step 2).
* **Keep only findings several runs flag, or that a validator passes (Cursor):** fewer false findings, but with one to
  three runs a vote drops most real ones, and a validator is one more model judging without a check that runs. It lost
  on finding enough in the only discovery round.
* **Count a perspective only after it agrees with marked examples (truescribe decision 0012):** measures each reviewer
  against the person, but no ask needs it, the person must mark ten examples per perspective first, and until then
  nothing would block. Left out of v1 (Open questions).
* **No frozen list, a fresh look at everything after each fix but no cap:** finds late problems sooner, but has no end;
  MAST lists "unaware of termination conditions" at 12.4% of agent failures. It lost on G2.
* **Count a repeat as the same checklist item failing anywhere:** simple, but it blames the author for a reviewer's own
  earlier miss; it lost to counting failed repairs, which is what the research measures.
* **EGM's synthesizer agent starts the reviewers:** closest to EGM, but a model then writes the briefs and cannot kill a
  late reviewer; the owner chose code-started processes (option A, decisions.md).
* **Targeted small edits only, never rewrites:** less new surface, but the research found whole-file rewrites caused
  fewer fix-and-break cycles in code than small edits; fresheyes allows a rewrite and treats it as a new cycle instead.
* **Build it inside truescribe:** no new plugin, but every user who wants reviews must install a document tool, and
  truescribe gains a second job; it lost on G6.

## Risks and mitigations

| Risk | Mitigation | What is left |
|---|---|---|
| A real problem is missed in round 1 | several runs per perspective for larger work; late finds noted in the report | a late problem waits until the person or a later review acts on it |
| A fix breaks text outside the changed lines | the break check sees the changed lines and the lines around them | far-reaching breaks wait for the next cycle |
| A reviewer judges wrongly, or one run's false finding reaches the list | evidence checked by code; duplicates merged; the author contests and the person rules | each false finding costs a contest or a needless fix (no vote, see step 1) |
| Cost of round 1 | runs scale with size; later rounds are small checks | a large kind is expensive by choice |
| The author rewrites to escape the list | a rewrite starts a new cycle with a full discovery; it is measured per round; two cycles in a row without a pass go to the person | the cost of one more discovery round |

## Cross-cutting concerns

* **Security:** see "What is locked, and what is not"; these are Claude Code's checks and hooks, not an operating-system
  sandbox.
* **Privacy:** reviewers send the files in their scope to the model provider the session already uses and nothing else;
  the state folder (`.fresheyes/` in the project) holds full copies of the work, unmasked because quote and fix checks
  run on them, and is kept out of git by a `.gitignore` fresheyes writes there. Reports and the chat line mask `secret_patterns`
  (spec.md).
* **Observability:** a record per round (state, findings, failed repairs, late finds, cost); `fresheyes status`; the
  one-line result in the chat; how often each cycle ends by round 1, 2, 3 or the person (`fresheyes status --stats`).

## Open questions

* Reviewers from another model family, and a refuter for contests, once a real case shows the need.
* Calibrating perspectives against marked examples (truescribe decision 0012), once wrong findings show the need.
