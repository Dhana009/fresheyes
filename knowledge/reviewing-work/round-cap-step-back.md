---
type: Idea
title: "Round cap, then step back"
description: "Use when a review loop has run several rounds and still does not pass. Cap the loop at three rounds; at the cap, stop fixing and ask the author to step back and reconsider the approach, with the person deciding what happens next, because extra rounds bring smaller gains and loops without a stop rule run on by habit."
tags: [reviewing-work, round-cap, stop-rule, termination, review-loop, convergence, step-back]
x-unfold-questions:
  - "How many review rounds should I allow before stopping?"
  - "My agent and its reviewer have gone back and forth all night; when should the loop end?"
  - "We run several review rounds by default because each one catches something; is that a mistake?"
  - "At the cap, should the agent try one more round or hand the work to a person?"
  - "What is a termination condition, or a stop rule for a review loop?"
  - "What is the difference between stopping at a fixed number of rounds and stopping when a score says done?"
  - "Do more refinement iterations or more debate rounds keep making the answer better?"
  - "What did Anthropic change when its code-review loop stopped converging?"
  - "What should the person decide when the loop reaches its limit?"
  - "Which number should I track to see whether my review loop converges?"
generated: { by: "claude-code/claude-opus-5-5", at: "2026-12-02T18:00:00Z" }
sources:
  - id: anthropic-review
    resource: ../references/reviewing-work/anthropic-code-review.md
    title: "How the Claude Code team does code review (Anthropic, claude.dev), as kept in the bank's excerpt. Anthropic, all rights reserved; short quotes; vendor"
  - id: mast
    resource: ../references/reviewing-work/cemri-2025-mast.md
    title: "Why Do Multi-Agent LLM Systems Fail? (MAST, Cemri et al., arXiv 2503.13657), as kept in the bank's excerpt"
  - id: madaan
    resource: ../references/reviewing-work/madaan-2023-self-refine.md
    title: "Self-Refine: Iterative Refinement with Self-Feedback (Madaan et al., arXiv 2303.17651), as kept in the bank's excerpt"
  - id: huang
    resource: ../references/reviewing-work/huang-2023-self-correct.md
    title: "Large Language Models Cannot Self-Correct Reasoning Yet (Huang et al., arXiv 2310.01798), as kept in the bank's excerpt"
  - id: research-debate
    resource: ../references/study-notes/reviewing-agent-work-research.md
    title: "Author's research notes on reviewing agent work: the section Debate and repeated rounds (secondhand claims marked)"
  - id: decisions
    resource: ../references/study-notes/review-plugin-rounds.md
    title: "Author's design notes for the review plugin: the section The author's decisions"
  - id: research-plugin
    resource: ../references/study-notes/reviewing-agent-work-research.md
    title: "Author's research notes on reviewing agent work: the section What it means for a review plugin"
  - id: rounds-design
    resource: ../references/study-notes/review-plugin-rounds.md
    title: "Author's design notes for the review plugin: the section The loop as designed in round 3"
  - id: harness
    resource: ../references/reviewing-work/anthropic-harness-design.md
    title: "Harness design for long-running application development (Anthropic Engineering), as kept in the bank's excerpt. Anthropic, all rights reserved; short quotes; vendor"
  - id: research-stop
    resource: ../references/study-notes/reviewing-agent-work-research.md
    title: "Author's research notes on reviewing agent work: the section Stopping and the person"
  - id: google-standard
    resource: ../references/reviewing-work/google-standard-of-review.md
    title: "Google Engineering Practices, The Standard of Code Review, as kept in the bank's excerpt. CC BY 3.0"
  - id: rounds-show
    resource: ../references/study-notes/review-plugin-rounds.md
    title: "Author's design notes for the review plugin: the section What the numbers show"
---

**Everyday example** (our own): lost while driving. After the third wrong turn around the same block, you stop the
car and look at the map, instead of trying a fourth turn.

## Problem

A review loop with no stop rule runs on. Anthropic: "An agent author and an agent reviewer can keep each other busy
indefinitely. One CLI PR went through more than fifty rounds of review and fixes overnight before its author stopped
it." They also named their own habit: "We'd gotten used to running several rounds by default, since each pass catches
something new."[^anthropic-review] In the MAST study of multi-agent failures, "Unaware of termination conditions" ("Lack
of recognition or understanding of the criteria that should trigger the termination of the agents' interaction,
potentially leading to unnecessary continuation") is 12.4% of failures.[^mast]

Extra rounds bring less and less. Self-Refine's scores per iteration: code optimisation 22.0, 27.0, 27.9, 28.8;
"diminishing returns in the improvement as the number of iterations increases".[^madaan] Debate is no better than plain
resampling at the same cost: with 9 responses, multi-agent debate scored 83.0 on GSM8K against 88.2 for
self-consistency.[^huang] Disputed cases ending in a wrong consensus rose from 14.2% at round 1 to 23.9% at round 3
(secondhand).[^research-debate]

## Solution

1. **Cap the loop at three rounds.** Anthropic: "A round cap. After three rounds, the reviewer asks the author to step
   back and reconsider the approach."[^anthropic-review] The author's rule: "3 rounds, then" the person.[^decisions]
2. **Pass earlier by rule, not by mood.** "pass when every frozen Blocker and Major is resolved and the diff review finds
   no new Blocker or Major; otherwise stop at round 3 and ask the person to step back".[^research-plugin] The rule for
   passing is set before the first round (see [Set the pass bar first](pass-bar-first.md)).
3. **At the cap, nothing more runs until the person decides.** In the author's design, when "the round number reaches
   round_cap" the work moves to "waiting_for_person ('step back and reconsider the approach')".[^rounds-design] The
   person may "uphold, overrule, answer, close, raise the cap by one, or reset with a reason".[^rounds-design]
4. **Track rounds-to-pass.** "The team now tracks rounds-to-pass alongside recall".[^anthropic-review]
5. **Run many rounds only when the change is risky.** Several rounds by default "can be worthwhile on a risky change, but
   not on every PR."[^anthropic-review]

## Why it works

Anthropic's convergence changes (the round cap, diff-only re-review, flagging the class of bug, no repeated findings)
moved the share of pull requests needing five or more rounds from 8.9% to 1.5%, mean reviews to pass from 2.08 to 1.32,
and passes after one review-and-fix round from 65% to 78%; the post does not split which change did which.[^anthropic-review]
Most of the gain of refinement comes early: constrained generation went from 29.0 to 40.3 in the first iteration and
then by smaller steps to 49.7.[^madaan] Stepping back targets the cause: when the same problems keep coming, the
approach may be wrong, not the last fix (see [A failed repair goes to the cause](failed-repair-to-cause.md)).

## Other options and limits

- **No cap.** Fifty rounds overnight.[^anthropic-review]
- **Stop when a score says stop.** Self-Refine's stop condition "either stops at a specified timestep t, or extracts a
  stopping indicator (e.g. a scalar stop score) from the feedback".[^madaan] Anthropic needed to calibrate its
  evaluator with few-shot examples, which "reduced score drift across iterations" (see
  [Set the pass bar first](pass-bar-first.md)).[^harness]
- **Limits of this idea:** "Work can stop with known problems; the cap number is a guess, not derived".[^research-stop]
  Google's guide still asks that work not stall: "Don't let a CL sit around because the author and the reviewer can't
  come to an agreement."[^google-standard]

## In practice

The author's review-plugin design ran three rounds with five fresh reviewers each. Blockers fell from 8 to 2 and stayed
at 2, while new findings stayed at 29, 23 and 25.[^rounds-show] The author's rule since 2026-12-02 ends the loop at
three rounds and hands it to the person.[^decisions] The full story is in
[Three review rounds of the review-plugin design](three-review-rounds.md).

## Related

Each line below is our own summary of that note.

- **[Set the pass bar first](pass-bar-first.md):** the earlier, normal way the loop ends.
- **[A failed repair goes to the cause](failed-repair-to-cause.md):** the limit on one item (two failed repairs), beside
  this limit on the whole loop.
- **[Contests go to the person](contests-go-to-the-person.md):** the person is also where a disputed finding goes.
- **Boiled frog (a page in another topic of the knowledge bank, not shipped):** a cost that grows slowly with no single warning; rounds-to-pass
  is such a number to watch.

[^anthropic-review]: How the Claude Code team does code review (Anthropic), [excerpt](../references/reviewing-work/anthropic-code-review.md)
[^mast]: Cemri et al. 2025, MAST, [excerpt](../references/reviewing-work/cemri-2025-mast.md)
[^madaan]: Madaan et al. 2023, Self-Refine, [excerpt](../references/reviewing-work/madaan-2023-self-refine.md)
[^huang]: Huang et al. 2023, LLMs Cannot Self-Correct Reasoning Yet, [excerpt](../references/reviewing-work/huang-2023-self-correct.md)
[^research-debate]: Author's research notes on reviewing agent work, [Debate and repeated rounds](../references/study-notes/reviewing-agent-work-research.md#debate-and-repeated-rounds)
[^decisions]: Author's design notes for the review plugin, [The author's decisions](../references/study-notes/review-plugin-rounds.md#the-authors-decisions)
[^research-plugin]: Author's research notes on reviewing agent work, [What it means for a review plugin](../references/study-notes/reviewing-agent-work-research.md#what-it-means-for-a-review-plugin)
[^rounds-design]: Author's design notes for the review plugin, [The loop as designed in round 3](../references/study-notes/review-plugin-rounds.md#the-loop-as-designed-in-round-3)
[^harness]: Harness design for long-running application development (Anthropic), [excerpt](../references/reviewing-work/anthropic-harness-design.md)
[^research-stop]: Author's research notes on reviewing agent work, [Stopping and the person](../references/study-notes/reviewing-agent-work-research.md#stopping-and-the-person)
[^google-standard]: Google Engineering Practices, The Standard of Code Review, [excerpt](../references/reviewing-work/google-standard-of-review.md)
[^rounds-show]: Author's design notes for the review plugin, [What the numbers show](../references/study-notes/review-plugin-rounds.md#what-the-numbers-show)
