# Why the fresheyes design review ran four rounds: the two causes

Date: 2026-12-03. Records: review-cycle1-list.md (round 1), r2-results.md, r3-results.md, r4-results.md in this folder.

What worked as the research said: one wide discovery, then only "is it fixed?" and "did the fix break anything?"; fresh fixers
and checkers; a cause finder on a twice-failed fix; the three-round cap handing the cycle to the person. Blocking findings fell
43 → 23 → 12, with no Blocker after round 1.

## Cause 1: the pass bar did not fit the kind of work

Round 1 defined Major as "a builder would build the wrong thing", and checkers applied it to every case the spec did not spell
out. A written design never passes that bar: each new paragraph gave 10 to 14 such findings (rounds 2, 3 and 4). The design
standard used for these documents (Ubl, "Design Docs at Google", in truescribe's design-doc skill) asks for the approach, the key
decisions and their trade-offs, and calls the rest an "implementation manual". Cases left unwritten are found by the build's tests.
Knowledge page: pass-bar-first ("agree what 'done' means"). The rule broken: the bar was set, but not for this kind of work.

## Cause 2: new work entered during the review

At the cap the rule is to stop and let the person decide. Instead four new parts (60 lines) were added and checked by the break
checker; 13 of round 4's findings sat in them. New work is new surface and needs its own discovery (knowledge page
fixes-add-surface); a review in progress only checks fixes.

## What changes

* fresheyes: each kind carries its own definitions of Blocker, Major and Nit; for a design, a case left unwritten is a test for
  the build, not a Major. Work added during a cycle that is not a fix of a listed finding starts a new cycle.
* This cycle: closed by the owner at the cap (decisions.md, 2026-12-03). The findings real under the right bar are fixed; every edge case
  becomes a named test in the build phases.
