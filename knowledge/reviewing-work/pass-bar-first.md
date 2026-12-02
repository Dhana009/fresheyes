---
type: Idea
title: "Set the pass bar first"
description: "Use when about to start a review of any work, by people or agents, and nothing yet says when it passes. Before the first review, agree what \"done\" means and which severities block (Blocker and Major block, Nits do not), fit the bar to the kind of work (for a design, a case left unwritten is a test for the build, not a Major), and keep that bar fixed for the whole cycle, so the review can end."
tags: [reviewing-work, pass-bar, definition-of-done, sprint-contract, severity, approval, review-loop, acceptance-criteria]
x-unfold-questions:
  - "What does it mean to set the pass bar before a review?"
  - "Before an AI review of my design document, what should I write down so the review can actually finish?"
  - "Every review round raises new nitpicks and nothing is ever approved; what is missing?"
  - "Should nits block an agent's change, or only blockers and majors?"
  - "What is a sprint contract, or a definition of done agreed with the evaluator?"
  - "What is the difference between approving work that improves things and waiting for work that is perfect?"
  - "Which severities of finding should stop a change from merging?"
  - "How do I stop an evaluator's scores drifting from one iteration to the next?"
  - "When is a review finished according to NASA's review item discrepancies?"
  - "Who agrees what done looks like: the agent doing the work or the agent checking it?"
  - "Checkers keep flagging every edge case my spec does not spell out as Major; is that the right severity for a design?"
  - "What counts as a Major finding in a design document, as against a finding in code?"
generated: { by: "claude-code/claude-opus-5-5", at: "2026-12-02T19:45:00Z" }
sources:
  - id: google-standard
    resource: ../references/reviewing-work/google-standard-of-review.md
    title: "Google Engineering Practices, The Standard of Code Review, as kept in the bank's excerpt. CC BY 3.0"
  - id: rounds-show
    resource: ../references/study-notes/review-plugin-rounds.md
    title: "Author's design notes for the review plugin: the section What the numbers show"
  - id: harness
    resource: ../references/reviewing-work/anthropic-harness-design.md
    title: "Harness design for long-running application development (Anthropic Engineering), as kept in the bank's excerpt. Anthropic, all rights reserved; short quotes; vendor"
  - id: research-bar
    resource: ../references/study-notes/reviewing-agent-work-research.md
    title: "Author's research notes on reviewing agent work: the section A pass bar fixed before review (secondhand claims marked)"
  - id: research-plugin
    resource: ../references/study-notes/reviewing-agent-work-research.md
    title: "Author's research notes on reviewing agent work: the section What it means for a review plugin"
  - id: decisions
    resource: ../references/study-notes/review-plugin-rounds.md
    title: "Author's design notes for the review plugin: the section The author's decisions"
  - id: rfc7282
    resource: ../references/reviewing-work/rfc7282-consensus.md
    title: "RFC 7282, On Consensus and Humming in the IETF (Resnick, 2014), as kept in the bank's excerpt"
  - id: heard
    resource: ../references/reviewing-work/heard-2022-second-round.md
    title: "Let's stop (usually) with the second round of review (Stephen Heard, 2022), as kept in the bank's excerpt. Short quotes with credit"
  - id: fresheyes-cause1
    resource: ../references/study-notes/fresheyes-review-rounds.md
    title: "Author's review records for the fresheyes design: the section Cause 1: the pass bar did not fit the kind of work"
  - id: fresheyes-changes
    resource: ../references/study-notes/fresheyes-review-rounds.md
    title: "Author's review records for the fresheyes design: the section What changes"
  - id: ubl
    resource: ../references/reviewing-work/ubl-2020-design-docs.md
    title: "Design Docs at Google (Malte Ubl, 2020), as kept in the bank's excerpt. No licence stated; short quotes with credit"
---

**Everyday example** (our own): a driving test. Before the drive, the examiner and the learner both know which
mistakes fail it and which are only noted, and nobody adds a new rule halfway down the road.

## Problem

A review with no agreed bar is judged against perfection, and perfection never arrives. Google's reviewer guide: "there
is no such thing as 'perfect' code—there is only better code."[^google-standard] Without a written bar, each round can
judge the work against more than the round before. In the author's own review loop, each round's reviewers were handed
more material (round 3 read the two earlier reports and the causes) and judged against the five standards plus
everything raised before; the notes call this "a reading, not a measurement".[^rounds-show]

Scores also drift when nothing anchors them. Anthropic calibrated its evaluator agent "using few-shot examples with
detailed score breakdowns", which "reduced score drift across iterations".[^harness] One study found that a stricter
scoring prompt alone lowered scores by 0.04 to 0.23 points (secondhand).[^research-bar]

## Solution

Before the first review of a cycle (a cycle is one piece of work reviewed until it passes), write the pass bar down and
keep it fixed until the cycle ends.[^research-plugin] Step by step:

1. **Say what "done" means for this piece of work.** Anthropic's generator agent (the one that builds) and evaluator
   agent (the one that checks) "negotiated a sprint contract: agreeing on what "done" looked like for that chunk of work
   before any code was written." The generator proposed what it would build and how success would be verified; the
   evaluator reviewed the proposal; "The two iterated until they agreed."[^harness] The contracts were granular: "Sprint
   3 alone had 27 criteria covering the level editor".[^harness]
2. **Say which severities block.** Blockers and Majors block; Nits do not. Google: a "Nit:" is "a point of polish that
   they could choose to ignore", and "it's not mandatory for the author to resolve it in this CL."[^google-standard] The
   author's research notes: "Which severities block, what 'done' means; reviewers get the frozen bar, not a growing pile
   of past reports."[^research-plugin]
3. **Fit the bar to the kind of work.** A severity means something different for a design than for code, so write
   what Blocker, Major and Nit mean for this kind of work. For a design (our reading of the sources in this step), Major means a wrong approach or key decision, an
   unmet goal, a false claim, or the design and its spec contradicting each other; a case the design leaves unwritten is a
   test for the build, not a Major.[^fresheyes-changes] The reason: a design doc "documents the high level implementation
   strategy and key design decisions with emphasis on the trade-offs that were considered during those decisions", and
   a doc that only says "This is how we are going to implement it" without trade-offs is what Ubl calls an
   implementation manual.[^ubl] Under a code-level bar ("a builder would build the wrong thing") a written design never
   passes: in the author's fresheyes review, each new paragraph gave 10 to 14 such findings per round (rounds 2, 3 and
   4).[^fresheyes-cause1] "Cases left unwritten are found by the build's tests."[^fresheyes-cause1]
4. **Say when it passes.** Google: "reviewers should favor approving a CL once it is in a state where it definitely
   improves the overall code health of the system being worked on, even if the CL isn't perfect."[^google-standard] The
   research notes turn this into a stop rule: "pass when every frozen Blocker and Major is resolved and the diff review
   finds no new Blocker or Major".[^research-plugin] NASA's version (secondhand): a review is complete when all review
   item discrepancies (RIDs) have an agreed disposition.[^research-bar]
5. **Give the bar to every reviewer, and only the bar.** Reviewers get the frozen bar, "not a growing pile of past
   reports".[^research-plugin]
6. **Keep it fixed for the cycle.** "Write the pass bar before the first review, and keep it fixed for the
   cycle."[^research-plugin]

Who writes it: in Anthropic's harness, the agent doing the work proposes and the checking agent agrees.[^harness] In the
author's review loop, setting the pass bar is the first step, before discovery.[^decisions] How often: once per cycle;
the sources give no other schedule.

## Why it works

A fixed bar gives the loop an end that does not depend on the reviewer running out of ideas. Google: "Instead of
seeking perfection, what a reviewer should seek is continuous improvement", and "Reviewers should not require the author
to polish every tiny piece of a CL before granting approval."[^google-standard] The IETF judges agreement the same way:
"Rough consensus is achieved when all issues are addressed, but not necessarily accommodated".[^rfc7282]

A granular bar also makes findings usable: the contracts were granular (Sprint 3 alone had 27 criteria), and the
evaluator's findings "were specific enough to act on without extra investigation".[^harness] And calibrating the
evaluator with few-shot examples "reduced score drift across iterations".[^harness]

## Other options and limits

- **Judge against perfection.** It never passes: "there is only better code".[^google-standard]
- **Let each round decide what matters.** The goalposts move. A journal editor who sent a revision to new reviewers:
  "I moved the goalposts."[^heard]
- **Cost and risk of a bar:** "Writing the bar costs time up front; a bar set too low passes weak work; one set too high
  never passes".[^research-bar]
- **One bar for every kind of work.** A bar written for code, applied to a design, turns every case the design leaves
  unwritten into a Major; the author's fresheyes review found "The rule broken: the bar was set, but not for this kind of
  work."[^fresheyes-cause1]
- **Limits of this idea:** a bar says when the work passes; it does not make reviewers find every problem. Real
  problems found late are handled by [Late finds are noted](late-finds-noted.md).

## In practice

The author's review-plugin design (a plugin in which fresh reviewer agents review a piece of work) went through three
review rounds; each round's reviewers were handed more material and judged against the five standards plus everything
raised before. Blockers fell from 8 to 2 to 2, but new findings did not fall (29, then 23, then
25): "The loop was converging on the most serious problems and not on the total count."[^rounds-show] The author then
decided the loop's order on 2026-12-02: "set the pass bar, find once widely (3 fresh runs per perspective, one frozen
list), then after fixes ask only "is it fixed?" and "did the fix break anything?"", in the author's words "got it clear".[^decisions]
The full story is in the case note [Three review rounds of the review-plugin design](three-review-rounds.md).

The fresheyes design (the author's review plugin) was then reviewed under that loop for four rounds. Round 1 defined
Major as "a builder would build the wrong thing", and checkers applied it to every case the spec did not spell out; each
new paragraph gave 10 to 14 such findings in rounds 2, 3 and 4.[^fresheyes-cause1] The change: "each kind carries its own
definitions of Blocker, Major and Nit; for a design, a case left unwritten is a test for the build, not a Major", and
"every edge case becomes a named test in the build phases".[^fresheyes-changes] The full story is in the case note
[The fresheyes design review](fresheyes-design-review.md).

## Related

Each line below is our own summary of that note.

- **[Find once, widely](find-once-widely.md):** the first step after the bar: one broad discovery round, merged into one
  frozen list.
- **[Round cap, then step back](round-cap-step-back.md):** the other way the loop ends, when the bar is not met after
  three rounds.
- **[Late finds are noted](late-finds-noted.md):** what happens to findings raised after discovery, on text that did not
  change.
- **[Nothing new during a review](nothing-new-during-a-review.md):** the bar stays fixed, and so does the work: only fixes
  of listed findings enter it during a cycle.
- **Review (a page in another topic of the knowledge bank, not shipped):** how one reviewer reads a change, in order, stopping at the first no; the
  pass bar says beforehand which "no" blocks.

[^google-standard]: Google Engineering Practices, The Standard of Code Review, [excerpt](../references/reviewing-work/google-standard-of-review.md)
[^rounds-show]: Author's design notes for the review plugin, [What the numbers show](../references/study-notes/review-plugin-rounds.md#what-the-numbers-show)
[^harness]: Harness design for long-running application development (Anthropic), [excerpt](../references/reviewing-work/anthropic-harness-design.md)
[^research-bar]: Author's research notes on reviewing agent work, [A pass bar fixed before review](../references/study-notes/reviewing-agent-work-research.md#a-pass-bar-fixed-before-review)
[^research-plugin]: Author's research notes on reviewing agent work, [What it means for a review plugin](../references/study-notes/reviewing-agent-work-research.md#what-it-means-for-a-review-plugin)
[^decisions]: Author's design notes for the review plugin, [The author's decisions](../references/study-notes/review-plugin-rounds.md#the-authors-decisions)
[^rfc7282]: RFC 7282, On Consensus and Humming in the IETF, [excerpt](../references/reviewing-work/rfc7282-consensus.md)
[^heard]: Heard 2022, Let's stop (usually) with the second round of review, [excerpt](../references/reviewing-work/heard-2022-second-round.md)
[^fresheyes-cause1]: Author's review records for the fresheyes design, [Cause 1: the pass bar did not fit the kind of work](../references/study-notes/fresheyes-review-rounds.md#cause-1-the-pass-bar-did-not-fit-the-kind-of-work)
[^fresheyes-changes]: Author's review records for the fresheyes design, [What changes](../references/study-notes/fresheyes-review-rounds.md#what-changes)
[^ubl]: Ubl 2020, Design Docs at Google, [excerpt](../references/reviewing-work/ubl-2020-design-docs.md)
