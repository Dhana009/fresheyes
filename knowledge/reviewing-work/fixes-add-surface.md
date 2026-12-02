---
type: Idea
title: "Fixes add new ground"
description: "Use when answering review findings makes the work grow, or when tempted to rewrite the whole work between rounds. Every fix adds new text that has to be reviewed, and complexity tends to rise round by round; review only the new text, keep a copy of every round, and treat a whole rewrite as a new cycle with a new discovery round."
tags: [reviewing-work, scope-creep, rewrite, snapshot, complexity, review-loop, growth]
x-unfold-questions:
  - "Why does each round of fixes give the reviewers more to find?"
  - "My design document grew by three quarters after one round of fixes; is that a problem?"
  - "Every answer to a finding added a new table or section, and the next round found problems in those; what went wrong?"
  - "Should I rewrite the whole document between review rounds or edit only the parts named?"
  - "What is the review surface, or the amount of new text a fix adds?"
  - "Why keep a copy of every review round instead of overwriting the document?"
  - "When does a revision count as a new piece of work that needs a fresh discovery round?"
  - "Does an evaluator's feedback push the generator toward more ambitious, more complex solutions?"
generated: { by: "claude-code/claude-opus-5-5", at: "2026-12-02T18:00:00Z" }
sources:
  - id: harness
    resource: ../references/reviewing-work/anthropic-harness-design.md
    title: "Harness design for long-running application development (Anthropic Engineering), as kept in the bank's excerpt. Anthropic, all rights reserved; short quotes; vendor"
  - id: rounds-numbers
    resource: ../references/study-notes/review-plugin-rounds.md
    title: "Author's design notes for the review plugin: the section The three rounds in numbers"
  - id: rounds-show
    resource: ../references/study-notes/review-plugin-rounds.md
    title: "Author's design notes for the review plugin: the section What the numbers show"
  - id: research-plugin
    resource: ../references/study-notes/reviewing-agent-work-research.md
    title: "Author's research notes on reviewing agent work: the section What it means for a review plugin"
  - id: rounds-design
    resource: ../references/study-notes/review-plugin-rounds.md
    title: "Author's design notes for the review plugin: the section The loop as designed in round 3"
  - id: heard
    resource: ../references/reviewing-work/heard-2022-second-round.md
    title: "Let's stop (usually) with the second round of review (Stephen Heard, 2022), as kept in the bank's excerpt. Short quotes with credit"
  - id: anthropic-review
    resource: ../references/reviewing-work/anthropic-code-review.md
    title: "How the Claude Code team does code review (Anthropic, claude.dev), as kept in the bank's excerpt. Anthropic, all rights reserved; short quotes; vendor"
  - id: madaan
    resource: ../references/reviewing-work/madaan-2023-self-refine.md
    title: "Self-Refine: Iterative Refinement with Self-Feedback (Madaan et al., arXiv 2303.17651), as kept in the bank's excerpt"
  - id: research-debate
    resource: ../references/study-notes/reviewing-agent-work-research.md
    title: "Author's research notes on reviewing agent work: the section Debate and repeated rounds (secondhand claims marked)"
  - id: research-damage
    resource: ../references/study-notes/reviewing-agent-work-research.md
    title: "Author's research notes on reviewing agent work: the section Damage and cycles"
  - id: research-open
    resource: ../references/study-notes/reviewing-agent-work-research.md
    title: "Author's research notes on reviewing agent work: the section Open questions"
  - id: rounds-causes
    resource: ../references/study-notes/review-plugin-rounds.md
    title: "Author's design notes for the review plugin: the section The causes after round 2"
---

**Everyday example** (our own): patching a coat. Each patch covers a hole, but each patch has its own new seams, and
those seams need checking too; if you sew a new coat instead, it is a new coat to inspect from collar to hem.

## Problem

Answering findings adds text, and new text is new ground to review. Anthropic, on its generator and evaluator agents:
"Implementation complexity also tended to increase across rounds, with the generator reaching for more ambitious
solutions in response to the evaluator's feedback." And "I regularly saw cases where I preferred a middle iteration over
the last one."[^harness]

In the author's review loop, the design grew from 235 lines to 411 (+75%) in one rewrite, then to 441 (+7%).[^rounds-numbers]
"Answering a finding often meant adding a table, a state machine or a threat model, each of which the next round
reviewed for the first time."[^rounds-show] Because the round-1 version was overwritten, there was no diff, and nobody
could say which findings sat on new text.[^rounds-show]

## Solution

1. **Expect growth and review only it.** New findings after round 1 must sit on changed text (see
   [Did the fix break anything?](did-the-fix-break-anything.md)).[^research-plugin]
2. **Keep a copy of every round.** "Keep a snapshot of every round and refuse whole rewrites inside a
   cycle."[^research-plugin] The snapshot also "makes cycles visible" and gives the cause finder a diff.[^research-plugin]
   In the author's design, the controller "copies the work and each file it links to into round-N/".[^rounds-design]
3. **A whole rewrite starts a new cycle.** "A rewrite starts a new cycle with a new discovery round, as a journal treats
   'essentially a different manuscript'."[^research-plugin] The journal editor's exceptions: substantial new experiments,
   much new data, or a reworked analysis that makes it essentially a different manuscript.[^heard]
4. **Fix the class, not only the spot.** Anthropic: "Flag the
   class of bug, so the author fixes every instance, not one line."[^anthropic-review]

## Why it works

Reviewing only new text keeps each round's ground small, and the snapshot makes "new text" something code can measure.
Self-Refine shows why more rounds of change are not free: gains shrink with each iteration ("diminishing returns"), and
quality can rise in one aspect while it falls in another.[^madaan] A middle version can be better than the last.[^harness]

## Other options and limits

- **Rewrite the whole work each round.** Every line becomes new ground; in the author's case, +75% in one
  rewrite.[^rounds-numbers]
- **Small targeted edits only.** Not proven safer: in code, whole-file edits damaged and cycled less than search/replace
  edits.[^research-debate] What is not mixed is "that new text needs reviewing and unchanged text should not need it
  again"; the notes add: "What the evidence supports is keeping a snapshot and a diff, and reviewing only the diff,
  whatever the edit style."[^research-damage]
- **Limits of this idea:** no study was found of targeted edits versus full rewrites for documents in a review
  loop.[^research-open]

## In practice

The author's review-plugin design went from 235 to 411 to 441 lines over three rounds of review and rewriting, while new
findings stayed at 29, 23 and 25.[^rounds-numbers] The lesson recorded with the causes: "The round-1 version of the design was
overwritten, so the cause finder had no diff: the snapshot per round (round-N/) is needed".[^rounds-causes] The full
story is in [Three review rounds of the review-plugin design](three-review-rounds.md).

## Related

Each line below is our own summary of that note.

- **[Did the fix break anything?](did-the-fix-break-anything.md):** the check that reviews the new ground, and only it.
- **[Round cap, then step back](round-cap-step-back.md):** when the work keeps growing past three rounds, the approach is
  reconsidered.
- **Small PRs (a page in another topic of the knowledge bank, not shipped):** a change does one thing and is small enough to follow in one sitting;
  small fixes keep the new ground small.

[^harness]: Harness design for long-running application development (Anthropic), [excerpt](../references/reviewing-work/anthropic-harness-design.md)
[^rounds-numbers]: Author's design notes for the review plugin, [The three rounds in numbers](../references/study-notes/review-plugin-rounds.md#the-three-rounds-in-numbers)
[^rounds-show]: Author's design notes for the review plugin, [What the numbers show](../references/study-notes/review-plugin-rounds.md#what-the-numbers-show)
[^research-plugin]: Author's research notes on reviewing agent work, [What it means for a review plugin](../references/study-notes/reviewing-agent-work-research.md#what-it-means-for-a-review-plugin)
[^rounds-design]: Author's design notes for the review plugin, [The loop as designed in round 3](../references/study-notes/review-plugin-rounds.md#the-loop-as-designed-in-round-3)
[^heard]: Heard 2022, Let's stop (usually) with the second round of review, [excerpt](../references/reviewing-work/heard-2022-second-round.md)
[^anthropic-review]: How the Claude Code team does code review (Anthropic), [excerpt](../references/reviewing-work/anthropic-code-review.md)
[^madaan]: Madaan et al. 2023, Self-Refine, [excerpt](../references/reviewing-work/madaan-2023-self-refine.md)
[^research-debate]: Author's research notes on reviewing agent work, [Debate and repeated rounds](../references/study-notes/reviewing-agent-work-research.md#debate-and-repeated-rounds)
[^research-damage]: Author's research notes on reviewing agent work, [Damage and cycles](../references/study-notes/reviewing-agent-work-research.md#damage-and-cycles)
[^research-open]: Author's research notes on reviewing agent work, [Open questions](../references/study-notes/reviewing-agent-work-research.md#open-questions)
[^rounds-causes]: Author's design notes for the review plugin, [The causes after round 2](../references/study-notes/review-plugin-rounds.md#the-causes-after-round-2)
