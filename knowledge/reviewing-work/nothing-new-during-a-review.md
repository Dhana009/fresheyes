---
type: Idea
title: "Nothing new during a review"
description: "Use when something new (a feature, a section, a change of plan) comes up while a review cycle is running, or when the round cap is reached and adding more seems the way out. During a cycle only fixes of listed findings enter the work; anything new waits for, or starts, a new cycle with its own discovery, and at the cap the person decides and nobody adds."
tags: [reviewing-work, scope-creep, moving-goalposts, review-cycle, round-cap, new-work, freeze]
x-unfold-questions:
  - "Can I add new work while a review is still in progress?"
  - "The owner approved four extra sections at the round cap; should they go into the same cycle?"
  - "Our fourth round found thirteen problems, all inside sections added after the third; what went wrong?"
  - "Should a feature requested mid-cycle go in now or wait for the next cycle?"
  - "What is scope creep, or moving the goalposts, in an agent checking loop?"
  - "What is the difference between fixing a listed finding and adding extra content?"
  - "At the round cap, who decides what happens, and can anyone add parts then?"
  - "Why does a change of plan need its own discovery round?"
  - "Why did the journal editor say sending a revision to fresh reviewers moved the goalposts?"
  - "Which edits are allowed between rounds of a cycle?"
generated: { by: "claude-code/claude-opus-5-5", at: "2026-12-02T19:45:00Z" }
sources:
  - id: fresheyes-cause2
    resource: ../references/study-notes/fresheyes-review-rounds.md
    title: "Author's review records for the fresheyes design: the section Cause 2: new work entered during the review"
  - id: fresheyes-changes
    resource: ../references/study-notes/fresheyes-review-rounds.md
    title: "Author's review records for the fresheyes design: the section What changes"
  - id: fresheyes-r4
    resource: ../references/study-notes/fresheyes-review-rounds.md
    title: "Author's review records for the fresheyes design: the section Round 4 (the extra round the author granted at the cap)"
  - id: heard
    resource: ../references/reviewing-work/heard-2022-second-round.md
    title: "Let's stop (usually) with the second round of review (Stephen Heard, 2022), as kept in the bank's excerpt. Short quotes with credit"
  - id: research-plugin
    resource: ../references/study-notes/reviewing-agent-work-research.md
    title: "Author's research notes on reviewing agent work: the section What it means for a review plugin"
  - id: decisions
    resource: ../references/study-notes/review-plugin-rounds.md
    title: "Author's design notes for the review plugin: the section The author's decisions"
---

**Everyday example** (our own): a house inspection before the sale. The inspector lists what must be fixed, and the
builder comes back only to show those fixes. If the owner adds a new room before the second visit, the inspector is not
checking fixes any more: the new room needs its own full inspection.

## Problem

A review cycle (one piece of work reviewed until it passes) ends only if the work under review stops changing in ways
nobody has looked at. New work added during the cycle (a feature, a section, a change of plan) is new ground, and the
later rounds were not built to review it: after the first round they only ask "is it fixed?" and "did the fix break
anything?".[^decisions]

In the author's fresheyes design review, at the round cap "the rule is to stop and let the person decide. Instead four
new parts (60 lines) were added and checked by the break checker; 13 of round 4's findings sat in them."[^fresheyes-cause2]
Round 4 had 15 blocking findings against 12 in round 3, and the new ones sat "mostly [in] the four additions (60 new
lines)".[^fresheyes-r4]

Journals see the same force from the other side. A journal editor on sending a revision to new reviewers: "I moved the
goalposts." Sending it back to the first reviewers was no better: "they'd already had their say", so he was "implicitly
asking them to find new issues to comment on."[^heard]

## Solution

1. **During a cycle, only fixes of listed findings enter the work.** A review in progress "only checks
   fixes".[^fresheyes-cause2] Anything that is not a fix of a finding on the frozen list waits.
2. **New work waits for, or starts, a new cycle with its own discovery.** "New work is new surface and needs its own
   discovery".[^fresheyes-cause2] The change written after the fresheyes review: "Work added during a cycle that is not a
   fix of a listed finding starts a new cycle."[^fresheyes-changes] The same rule holds for a whole rewrite: "A rewrite
   starts a new cycle with a new discovery round, as a journal treats 'essentially a different manuscript'."[^research-plugin]
3. **At the round cap, the person decides; nobody adds.** "At the cap the rule is to stop and let the person
   decide."[^fresheyes-cause2] The person may close the cycle; the fresheyes cycle was "closed by the author at the cap
   (2026-12-03)", with the findings real under the right bar fixed and "every edge case becomes a named test in the
   build phases".[^fresheyes-changes]
4. **What counts as new.** The sources name a feature, a section or part, and a change of plan or a rewrite; they give no
   line count below which an addition is still a fix.

## Why it works

Each round after discovery checks a known list against a known diff. New text has no finding list of its own, so the
only check it gets is the break checker reading it for the first time, and that reading is a discovery round in
disguise: in fresheyes, 13 of round 4's findings sat in the 60 added lines.[^fresheyes-cause2] Keeping new work out keeps
the goalposts where the cycle set them,[^heard] and starting a new cycle gives the new work the wide discovery the
loop gives every first review.[^research-plugin]

## Other options and limits

- **Add it now, because the person approved it.** The four fresheyes additions were the author's own (round 4 checked
  "the author's four additions").[^fresheyes-r4] Approval says the work is wanted; it does not make it reviewed, and it
  still brought 13 findings into a round meant to check fixes.[^fresheyes-cause2]
- **Send the revised work to fresh reviewers.** That moves the goalposts.[^heard]
- **Limits of this idea:** it does not say new work is wrong, only that it belongs to its own cycle; and the sources give
  no rule for a small addition that a fix truly needs.

## In practice

In the fresheyes design review, round 3 was the cap and the cycle went to the person.[^fresheyes-changes] The author
granted an extra round; it checked three cuts and four additions, and its new findings sat mostly in the additions'
60 lines (13 Major new, 15 blocking in all).[^fresheyes-r4] The cause written afterwards names this as cause 2, "new work
entered during the review", and the rule added to fresheyes is that such work starts a new cycle.[^fresheyes-cause2]
[^fresheyes-changes] The full story is in the case note [The fresheyes design review](fresheyes-design-review.md).

## Related

Each line below is our own summary of that note.

- **[Fixes add new ground](fixes-add-surface.md):** every fix adds text to review; new work adds more, and a whole
  rewrite is a new cycle.
- **[Round cap, then step back](round-cap-step-back.md):** at three rounds the loop stops and the person decides what
  happens next.
- **[Set the pass bar first](pass-bar-first.md):** the bar is fixed for the cycle; this note keeps the work fixed too,
  except for fixes.
- **[Did the fix break anything?](did-the-fix-break-anything.md):** the check that reads changed text; it is built for
  fixes, not for new parts.

[^fresheyes-cause2]: Author's review records for the fresheyes design, [Cause 2: new work entered during the review](../references/study-notes/fresheyes-review-rounds.md#cause-2-new-work-entered-during-the-review)
[^fresheyes-changes]: Author's review records for the fresheyes design, [What changes](../references/study-notes/fresheyes-review-rounds.md#what-changes)
[^fresheyes-r4]: Author's review records for the fresheyes design, [Round 4 (the extra round the author granted at the cap)](../references/study-notes/fresheyes-review-rounds.md#round-4-the-extra-round-the-author-granted-at-the-cap)
[^heard]: Heard 2022, Let's stop (usually) with the second round of review, [excerpt](../references/reviewing-work/heard-2022-second-round.md)
[^research-plugin]: Author's research notes on reviewing agent work, [What it means for a review plugin](../references/study-notes/reviewing-agent-work-research.md#what-it-means-for-a-review-plugin)
[^decisions]: Author's design notes for the review plugin, [The author's decisions](../references/study-notes/review-plugin-rounds.md#the-authors-decisions)
