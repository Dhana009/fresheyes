---
type: Idea
title: "Did the fix break anything?"
description: "Use when a fix has been made after a review and you need to know whether it damaged something. A fresh check reviews only the changed text (the diff between this round's snapshot and the last), without the old finding list, because fixes often break parts that were correct and can cycle between right and wrong."
tags: [reviewing-work, regression, diff-review, damage, oscillation, cycles, review-loop, snapshot]
x-unfold-questions:
  - "After a fix, how do I check that it did not break anything else?"
  - "A fix after review broke code that was correct before; how do I check only the changed lines for damage?"
  - "The same lines keep being changed back and forth between review rounds; what is happening?"
  - "Should the checker of a fix see the old list of findings or only the changed text?"
  - "What is a diff-only re-review, or a regression check on changed lines?"
  - "Do search/replace edits damage correct code more than whole-file edits?"
  - "How often do models damage code that was already correct when asked to fix it?"
  - "Why keep a snapshot of every review round?"
  - "What should I do with problems found on text that did not change in this round?"
  - "Why do repeated fixes cycle, adding and removing the same changes again?"
generated: { by: "claude-code/claude-opus-5-5", at: "2026-12-02T18:00:00Z" }
sources:
  - id: wanglin
    resource: ../references/reviewing-work/wanglin-2026-iterative-bug-fixing.md
    title: "If It's Not Buggy, Don't Fix It (Wang-Lin, Isopoussu, Mahon, arXiv 2609.10123), as kept in the bank's excerpt. CC BY 4.0"
  - id: madaan
    resource: ../references/reviewing-work/madaan-2023-self-refine.md
    title: "Self-Refine: Iterative Refinement with Self-Feedback (Madaan et al., arXiv 2303.17651), as kept in the bank's excerpt"
  - id: research-freeze
    resource: ../references/study-notes/reviewing-agent-work-research.md
    title: "Author's research notes on reviewing agent work: the section Freezing the finding list"
  - id: research-plugin
    resource: ../references/study-notes/reviewing-agent-work-research.md
    title: "Author's research notes on reviewing agent work: the section What it means for a review plugin"
  - id: research-damage
    resource: ../references/study-notes/reviewing-agent-work-research.md
    title: "Author's research notes on reviewing agent work: the section Damage and cycles"
  - id: rounds-design
    resource: ../references/study-notes/review-plugin-rounds.md
    title: "Author's design notes for the review plugin: the section The loop as designed in round 3"
  - id: decisions
    resource: ../references/study-notes/review-plugin-rounds.md
    title: "Author's design notes for the review plugin: the section The author's decisions"
  - id: anthropic-review
    resource: ../references/reviewing-work/anthropic-code-review.md
    title: "How the Claude Code team does code review (Anthropic, claude.dev), as kept in the bank's excerpt. Anthropic, all rights reserved; short quotes; vendor"
  - id: research-debate
    resource: ../references/study-notes/reviewing-agent-work-research.md
    title: "Author's research notes on reviewing agent work: the section Debate and repeated rounds (secondhand claims marked)"
  - id: rounds-show
    resource: ../references/study-notes/review-plugin-rounds.md
    title: "Author's design notes for the review plugin: the section What the numbers show"
  - id: rounds-causes
    resource: ../references/study-notes/review-plugin-rounds.md
    title: "Author's design notes for the review plugin: the section The causes after round 2"
---

**Everyday example** (our own): after a plumber fixes the kitchen tap, you check the pipes he touched for new
leaks; you do not re-inspect the whole house, and you do not ask him to "improve" the pipes that were not leaking.

## Problem

A fix can damage what was already right, more often than it repairs what was wrong. On C++ programs, with no history
between steps: "the rate of repair of buggy programs is less than that of the damage to correct programs". A correct
program sent back for fixing with small search/replace edits was broken 29.3% of the time (Gemini 2.5 Flash-Lite) and
42.4% (Qwen2.5-7B) at temperature 0. The authors: "LLMs are overeager to find (pseudo-)bugs, causing correct programs to
fail".[^wanglin]

Fixes can also cycle. The same study saw loops where "the same changes are added and removed again ad infinitum", and
"SRBs [search/replace blocks] induce significantly more cycles than whole-edits".[^wanglin] Improving one aspect can
worsen another: in Self-Refine, "the output quality can vary during iteration with improvement in one aspect but
decline in another aspect."[^madaan]

A fix can also break text outside its own change, such as a reference elsewhere that is now wrong.[^research-freeze]

## Solution

After the repairs, run one more fresh check, on the changed text only.

1. **Keep a snapshot of every round.** The diff between this round and the last is what the check reads; without
   snapshots there is no diff.[^research-plugin] [^research-damage]
2. **Review only what changed, for new problems.** "Review only what changed for new problems, and only at Blocker or
   Major. New findings must cite changed lines; findings on unchanged text are 'late'."[^research-plugin]
3. **Do not hand the checker the old finding list.** It looks at the change as new; checking the old findings is the job
   of [Is it fixed?](is-it-fixed.md). In the author's design, "reviewers never see their own earlier findings and are
   not anchored by them."[^rounds-design]
4. **Do not send correct parts back to be "fixed".** "'correct' must be decided by a check, not by the
   fixer".[^research-damage]
5. **Watch for a repeat state.** The study stopped a chain when a state repeated; a snapshot per round makes such a
   repeat visible.[^wanglin] [^research-damage]

The author set these two questions as the only ones after a fix: "is it fixed?" and "did the fix break
anything?".[^decisions]

## Why it works

Most of what a whole re-review reports is old. At Anthropic, "about 59%" of what the reviewer kept flagging "was code
that had been there since the reviewer's first pass"; the fix was "Diff-only re-review after the first few
passes".[^anthropic-review] Looking only at the change keeps new ground small, and keeping the old list away keeps the
checker from hunting for the old problems again.

"What the evidence supports is keeping a snapshot and a diff, and reviewing only the diff, whatever the edit
style."[^research-damage]

## Other options and limits

- **Re-review the whole work each round.** It mostly re-finds old problems.[^anthropic-review]
- **Trust the fixer.** Models are "overeager to find (pseudo-)bugs".[^wanglin]
- **Targeted edits instead of rewrites.** The evidence is mixed: in code, whole-file edits damaged less than
  search/replace edits (damage 0.165 against 0.293 for Gemini; 0.099 against 0.424 for Qwen).[^wanglin] In constrained
  generation, "regeneration may introduce new violations that were not present in the original output" (secondhand).[^research-debate]
- **Limits of this idea:** a fix can break text outside its diff; this check "needs a way to name what each change
  touches".[^research-freeze] The evidence on damage comes from code and two small models.[^wanglin]

## In practice

In the author's review-plugin design, the whole document was rewritten between rounds and the round-1 version was
overwritten, so "Nobody can now say how many round-3 findings sit on rewritten text and how many on text that never
changed."[^rounds-show] The lesson recorded with the causes: "the snapshot per round (round-N/) is
needed".[^rounds-causes] The full story is in [Three review rounds of the review-plugin design](three-review-rounds.md).

## Related

Each line below is our own summary of that note.

- **[Is it fixed?](is-it-fixed.md):** the other question after a fix, about each old finding.
- **[Fixes add new ground](fixes-add-surface.md):** why the changed text grows, and why a whole rewrite starts a new
  cycle.
- **[Late finds are noted](late-finds-noted.md):** what happens to findings on text that did not change.
- **Never break (a page in another topic of the knowledge bank, not shipped):** anything you do not want broken needs an automated test; a test
  is the outside check this idea prefers where one exists.

[^wanglin]: Wang-Lin, Isopoussu and Mahon 2026, If It's Not Buggy, Don't Fix It, [excerpt](../references/reviewing-work/wanglin-2026-iterative-bug-fixing.md)
[^madaan]: Madaan et al. 2023, Self-Refine, [excerpt](../references/reviewing-work/madaan-2023-self-refine.md)
[^research-freeze]: Author's research notes on reviewing agent work, [Freezing the finding list](../references/study-notes/reviewing-agent-work-research.md#freezing-the-finding-list)
[^research-plugin]: Author's research notes on reviewing agent work, [What it means for a review plugin](../references/study-notes/reviewing-agent-work-research.md#what-it-means-for-a-review-plugin)
[^research-damage]: Author's research notes on reviewing agent work, [Damage and cycles](../references/study-notes/reviewing-agent-work-research.md#damage-and-cycles)
[^rounds-design]: Author's design notes for the review plugin, [The loop as designed in round 3](../references/study-notes/review-plugin-rounds.md#the-loop-as-designed-in-round-3)
[^decisions]: Author's design notes for the review plugin, [The author's decisions](../references/study-notes/review-plugin-rounds.md#the-authors-decisions)
[^anthropic-review]: How the Claude Code team does code review (Anthropic), [excerpt](../references/reviewing-work/anthropic-code-review.md)
[^research-debate]: Author's research notes on reviewing agent work, [Debate and repeated rounds](../references/study-notes/reviewing-agent-work-research.md#debate-and-repeated-rounds)
[^rounds-show]: Author's design notes for the review plugin, [What the numbers show](../references/study-notes/review-plugin-rounds.md#what-the-numbers-show)
[^rounds-causes]: Author's design notes for the review plugin, [The causes after round 2](../references/study-notes/review-plugin-rounds.md#the-causes-after-round-2)
