---
type: Case
title: "The fresheyes design review"
description: "Use when you want a worked example of the review loop run as designed, and of what still went wrong. The fresheyes design went through four rounds: blocking findings 43, 23, 12, then 15, no Blocker after round 1, a cause finder at the cap and three cuts; two causes kept it going: a pass bar that did not fit a design, and new work added during the review."
tags: [case, reviewing-work, review-loop, fresheyes, pass-bar, round-cap, new-work]
x-unfold-questions:
  - "What happened in the fresheyes design review?"
  - "Is there a worked example of a loop where blocking findings fell from 43 to 12?"
  - "Why did round four find more blocking problems than round three?"
  - "What did the cause finder do at the round cap, and what were the three cuts?"
  - "Where did the new findings sit each round after the fixes?"
  - "In the fresheyes review, what worked and what did not?"
  - "Why did every new paragraph of a spec bring ten to fourteen Major findings?"
  - "What changed in the plugin after its own four rounds?"
  - "How much did the spec grow after the first round of fixes?"
  - "How does this case differ from the earlier three-round case that ran before the new loop?"
generated: { by: "claude-code/claude-opus-5-5", at: "2026-12-02T19:45:00Z" }
sources:
  - id: fresheyes-top
    resource: ../references/study-notes/fresheyes-review-rounds.md
    title: "Author's review records for the fresheyes design: the section Why the fresheyes design review ran four rounds: the two causes"
  - id: fresheyes-cause1
    resource: ../references/study-notes/fresheyes-review-rounds.md
    title: "Author's review records for the fresheyes design: the section Cause 1: the pass bar did not fit the kind of work"
  - id: fresheyes-cause2
    resource: ../references/study-notes/fresheyes-review-rounds.md
    title: "Author's review records for the fresheyes design: the section Cause 2: new work entered during the review"
  - id: fresheyes-changes
    resource: ../references/study-notes/fresheyes-review-rounds.md
    title: "Author's review records for the fresheyes design: the section What changes"
  - id: fresheyes-r2
    resource: ../references/study-notes/fresheyes-review-rounds.md
    title: "Author's review records for the fresheyes design: the section Round 2: is it fixed? did the fixes break anything?"
  - id: fresheyes-r3
    resource: ../references/study-notes/fresheyes-review-rounds.md
    title: "Author's review records for the fresheyes design: the section Round 3 (the round cap)"
  - id: fresheyes-r4
    resource: ../references/study-notes/fresheyes-review-rounds.md
    title: "Author's review records for the fresheyes design: the section Round 4 (the extra round the author granted at the cap)"
  - id: fresheyes-cuts
    resource: ../references/study-notes/fresheyes-review-rounds.md
    title: "Author's review records for the fresheyes design: the section Round 4 fixes: the three cuts approved at the cap"
---

**In one line:** fresheyes, the author's review plugin, had its own design reviewed under the loop the author chose
after the earlier three-round case; blocking findings fell 43 → 23 → 12 with no Blocker after round 1, then rose to 15
in an extra round, and the written causes were a pass bar that did not fit a design and new work added during the
review.[^fresheyes-top] [^fresheyes-r4]

## The situation

fresheyes is a review plugin in which fresh agent reviewers review a piece of work. Its design (a design document and a
spec) was reviewed in cycle 1 under the loop: one wide discovery, then only "is it fixed?" and "did the fix break
anything?"; fresh fixers and checkers; a cause finder on a twice-failed fix; the three-round cap handing the cycle to the
person.[^fresheyes-top] The pass bar: "Blocker and Major block".[^fresheyes-r2] Round 1 defined Major as "a builder would
build the wrong thing".[^fresheyes-cause1]

## What was done

| Round | Fix checks | New blocking findings | Blocking in all | Where the new ones sat |
|---|---|---|---|---|
| 1 | – | – | 43 | whole design |
| 2 | 34 of 43 fixed, 9 partly | 0 Blocker, 14 Major (2 Nit) | 23 | text the round-1 fixes added |
| 3 (the cap) | 20 of 23 fixed, 3 partly | 0 Blocker, 10 Major (2 Nit) | 12 | text the round-2 fixes added |
| 4 (extra round) | 10 of 12 fixed, 2 partly | 0 Blocker, 13 Major (3 Nit) | 15 | mostly the four additions (60 new lines) |

The table is from the author's round records.[^fresheyes-r2] [^fresheyes-r3] [^fresheyes-r4]

- Round 2's fixes grew design.md from 241 to 348 lines and spec.md from 183 to 370 lines; "most new findings sit in the
  new text".[^fresheyes-r2]
- Round 3's fixer kept both files under their line counts (design 348 → 345, spec 370 → 367). Three items were partly
  fixed a second time, so they went to the cause finder.[^fresheyes-r3]
- "Round 3 is the cap: the cycle goes to the person, with a cause finder's proposal for the repeated items."[^fresheyes-r3]
- At the cap the author approved three cuts: "1 = late finds only noted, nothing carried between cycles, author-written
  cause entries cut (the cause finder stays); 2 = the request is an explicit input to `review`, prompt capture cut, locks
  described as accident guards; 3 = truescribe's move leaves this spec". The cuts shrank the files (design.md 345 → 340,
  spec.md 367 → 345).[^fresheyes-cuts]
- The author also granted an extra round, which checked the three cuts and four additions the author approved (fixer size
  budget, plugboard hub switches, how others use it, automatic review).[^fresheyes-r4]

## What happened

- "Every Blocker and Major of rounds 1–3 is fixed except two small partly items. New findings keep appearing only in
  newly written text, at about 10–14 per round."[^fresheyes-r4]
- Cause 1, the pass bar did not fit the kind of work: checkers applied the code-level Major to every case the spec did
  not spell out, and "A written design never passes that bar: each new paragraph gave 10 to 14 such findings (rounds 2,
  3 and 4)." "The rule broken: the bar was set, but not for this kind of work."[^fresheyes-cause1]
- Cause 2, new work entered during the review: at the cap, "four new parts (60 lines) were added and checked by the break
  checker; 13 of round 4's findings sat in them."[^fresheyes-cause2]
- The cycle was closed by the author at the cap (2026-12-03). "The findings real under the right bar are fixed; every
  edge case becomes a named test in the build phases."[^fresheyes-changes]

### What worked and what did not

| Worked | Did not |
|---|---|
| One wide discovery, then only the two checks; fresh fixers and checkers; the cause finder on twice-failed fixes; the cap handing the cycle to the person[^fresheyes-top] | A Major defined for code, applied to a design[^fresheyes-cause1] |
| Blocking findings 43 → 23 → 12, no Blocker after round 1[^fresheyes-top] | New parts added at the cap instead of the person only deciding[^fresheyes-cause2] |

### What changes

"each kind carries its own definitions of Blocker, Major and Nit; for a design, a case left unwritten is a test for the
build, not a Major. Work added during a cycle that is not a fix of a listed finding starts a new cycle."[^fresheyes-changes]

## Ideas it shows

- **[Set the pass bar first](pass-bar-first.md):** the bar was set, but not for this kind of work.[^fresheyes-cause1]
- **[Nothing new during a review](nothing-new-during-a-review.md):** 60 added lines held 13 of round 4's
  findings.[^fresheyes-cause2]
- **[Fixes add new ground](fixes-add-surface.md):** spec.md grew 183 → 370 lines in one round of fixes, and most new
  findings sat in the new text.[^fresheyes-r2]
- **[Find once, widely](find-once-widely.md), [Is it fixed?](is-it-fixed.md) and
  [Did the fix break anything?](did-the-fix-break-anything.md):** the loop that brought blocking findings from 43 to
  12.[^fresheyes-top]
- **[A failed repair goes to the cause](failed-repair-to-cause.md):** three items partly fixed twice went to the cause
  finder.[^fresheyes-r3]
- **[Round cap, then step back](round-cap-step-back.md):** round 3 handed the cycle to the person.[^fresheyes-r3]
- **[Three review rounds of the review-plugin design](three-review-rounds.md):** the earlier case whose lessons set this
  loop.

[^fresheyes-top]: Author's review records for the fresheyes design, [Why the fresheyes design review ran four rounds](../references/study-notes/fresheyes-review-rounds.md#why-the-fresheyes-design-review-ran-four-rounds-the-two-causes)
[^fresheyes-cause1]: Author's review records for the fresheyes design, [Cause 1: the pass bar did not fit the kind of work](../references/study-notes/fresheyes-review-rounds.md#cause-1-the-pass-bar-did-not-fit-the-kind-of-work)
[^fresheyes-cause2]: Author's review records for the fresheyes design, [Cause 2: new work entered during the review](../references/study-notes/fresheyes-review-rounds.md#cause-2-new-work-entered-during-the-review)
[^fresheyes-changes]: Author's review records for the fresheyes design, [What changes](../references/study-notes/fresheyes-review-rounds.md#what-changes)
[^fresheyes-r2]: Author's review records for the fresheyes design, [Round 2](../references/study-notes/fresheyes-review-rounds.md#round-2-is-it-fixed-did-the-fixes-break-anything)
[^fresheyes-r3]: Author's review records for the fresheyes design, [Round 3 (the round cap)](../references/study-notes/fresheyes-review-rounds.md#round-3-the-round-cap)
[^fresheyes-r4]: Author's review records for the fresheyes design, [Round 4 (the extra round)](../references/study-notes/fresheyes-review-rounds.md#round-4-the-extra-round-the-author-granted-at-the-cap)
[^fresheyes-cuts]: Author's review records for the fresheyes design, [Round 4 fixes: the three cuts approved at the cap](../references/study-notes/fresheyes-review-rounds.md#round-4-fixes-the-three-cuts-approved-at-the-cap)
