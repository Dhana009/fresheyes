---
status: accepted
date: 2026-12-03
decision-makers: the owner
---

# Make fresheyes the default review for any work, with levels and measurement

## Context and Problem Statement

fresheyes v0.1 reviews one file of a known kind, and only when someone calls it. Agents start most reviews themselves,
usually through a subagent, so fresheyes is not used. The owner, 2026-12-03: "When the agent is supposed to review some
work… this becomes the default system"; "it can be any kind of review"; "light, medium, strong"; "don't make hard
couplings"; "we should be able to measure whether this system is actually working or not".

## Decision Drivers

* Any work, by default, for agents.
* Depth that fits the risk, picked by the agent or confirmed by the person, and configurable.
* No new coupling to other plugins.
* Measured weekly, so the system can be improved.

## Considered Options

* A guide in the session plus a one-time ask when a subagent task sounds like a review, with levels and a log (chosen)
* A skill only
* A hook that rewrites every review subagent into a fresheyes review
* A model that decides "is this a review?" and picks the level

## Decision Outcome

Chosen option: "A guide in the session plus a one-time ask…", because it reaches the agent at the moment it is about
to review, never blocks twice, and lives inside fresheyes. The details are in `docs/design/v0.2/design.md` and
`spec.md`. The nine agreed choices:
1. any files as the work;
2. general perspectives (asked, correct, harm, plus a quick one for light) and the agent's own check lines;
3. light, medium and strong levels in place of size rows;
4. the agent picks the level by risk, with fixed minimums, and `confirm_level` can ask the person;
5. the guide plus the ask (`ask_on_subagent`);
6. a fresh fixer by default, the author for non-text work;
7. a hub tab;
8. no couplings;
9. a log of every ask and review with a weekly report of cost, findings, and over-picked, missed and noisy levels,
   each number beside its decision rule.

### Consequences

* Good, because any agent review can go through the fresh-review loop, at a depth that fits.
* Good, because the weekly report shows whether the levels and the ask work, and what to change.
* Bad, because a subagent task that is not a review but uses a review word is denied once. The log counts these.
* Bad, because the v0.1 size rows and `runs_per_perspective` are removed, so a v0.1 settings file that sets them is
  ignored, with a warning.

### Confirmation

The live tests in `docs/design/v0.2/plan.md` step 5: four sessions not told about fresheyes each use it for their
review; the hub tab shows them; a forced weekly report has numbers and rule lines.

## Pros and Cons of the Options

### A skill only

* Good, because it is the least code.
* Bad, because a skill description reached 0 of 3 agents in the owner's count.

### Rewriting every review subagent

* Good, because no review escapes.
* Bad, because it silently changes tasks that are not reviews, and couples fresheyes to every subagent.

### A model decides and picks the level

* Good, because it is more accurate than a word list.
* Bad, because every subagent start pays for and waits on a model call. It may come later if the log shows the word list
  failing.

## More Information

Research: `knowledge/research/review-depth-and-when-to-review.md`. Knowledge page:
`knowledge/reviewing-work/review-depth-follows-risk.md`.
