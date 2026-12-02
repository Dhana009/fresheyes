---
type: Idea
title: "Late finds are noted"
description: "Use when a review round after the first raises a new finding on text that did not change. Log it for later instead of blocking the work, unless it is a Blocker with evidence a check can run; standards bodies and journals treat late comments the same way, and most late finds are old problems an earlier round missed."
tags: [reviewing-work, late-findings, non-blocking, pre-existing, review-loop, goalposts, follow-up]
x-unfold-questions:
  - "What should I do with a new review finding on text that never changed since the first round?"
  - "The third review round found new problems in old parts of the document; do they block the work?"
  - "My review loop never ends because every round finds something new in untouched text; how do I stop that?"
  - "Should a serious problem found late still block, and how do I decide which ones may?"
  - "What is a pre-existing finding, or an issue noted for future consideration?"
  - "Should a pre-existing problem in unchanged text block the work the way a problem the fix created does?"
  - "How do ISO standards and journals handle new comments in later review rounds?"
  - "Where do late findings go so they are not lost?"
  - "How do I tag a finding as pre-existing, so a bug the change did not introduce is not blamed on its author?"
generated: { by: "claude-code/claude-opus-5-5", at: "2026-12-02T18:00:00Z" }
sources:
  - id: anthropic-review
    resource: ../references/reviewing-work/anthropic-code-review.md
    title: "How the Claude Code team does code review (Anthropic, claude.dev), as kept in the bank's excerpt. Anthropic, all rights reserved; short quotes; vendor"
  - id: heard
    resource: ../references/reviewing-work/heard-2022-second-round.md
    title: "Let's stop (usually) with the second round of review (Stephen Heard, 2022), as kept in the bank's excerpt. Short quotes with credit"
  - id: research-plugin
    resource: ../references/study-notes/reviewing-agent-work-research.md
    title: "Author's research notes on reviewing agent work: the section What it means for a review plugin"
  - id: rounds-design
    resource: ../references/study-notes/review-plugin-rounds.md
    title: "Author's design notes for the review plugin: the section The loop as designed in round 3"
  - id: research-late
    resource: ../references/study-notes/reviewing-agent-work-research.md
    title: "Author's research notes on reviewing agent work: the section Late finds in standards and journals (secondhand claims marked)"
  - id: research-freeze
    resource: ../references/study-notes/reviewing-agent-work-research.md
    title: "Author's research notes on reviewing agent work: the section Freezing the finding list"
  - id: rounds-show
    resource: ../references/study-notes/review-plugin-rounds.md
    title: "Author's design notes for the review plugin: the section What the numbers show"
  - id: decisions
    resource: ../references/study-notes/review-plugin-rounds.md
    title: "Author's design notes for the review plugin: the section The author's decisions"
---

**Everyday example** (our own): a house inspection after repairs. The inspector checks the repairs; if he
notices old wallpaper peeling in a room nobody touched, he writes it on next year's list instead of refusing to sign off
the repair, unless it is a gas leak.

## Problem

Later review rounds keep raising new findings on text that did not change, and if each one blocks, the loop never
ends. Most of them are not new: at Anthropic, "about 59%" of what the reviewer kept flagging "was code that had been
there since the reviewer's first pass. The reviewer was rarely finding new bugs, it was finding a few more old ones each
round."[^anthropic-review] Sending work back to reviewers also invites new objections: re-using them meant "implicitly
asking them to find new issues to comment on".[^heard]

It also blames the wrong person. Anthropic tags each finding "Important, Nit, or Pre-existing, so a bug the PR didn't
introduce doesn't look like the author's fault".[^anthropic-review]

## Solution

After discovery, a new finding on unchanged text is a late find. It is logged, not blocking, with one exit.

1. **Tell late finds apart by place.** "New findings must cite changed lines; findings on unchanged text are
   'late'."[^research-plugin] In the author's design, code "marks a finding pre-existing when its quote was already in
   the cycle's first snapshot (so the author is not blamed for what was there before)".[^rounds-design]
2. **Log them for later.** "Late finds do not block, with one exit. Logged for later, unless a Blocker with a run-it check
   behind it."[^research-plugin]
3. **The exit is narrow and needs evidence.** A late Blocker may block only with a check that can be run (see
   [Evidence before verdict](evidence-before-verdict.md)); "the exception needs a rule (evidence, not
   opinion)".[^research-late]
4. **Sweep old problems separately.** Anthropic: "Review agents also run nightly over existing code, helping us catch old
   bugs before they show up somewhere else."[^anthropic-review]

Who decides what is late: code, by whether the quote was in the first snapshot.[^rounds-design] How often the separate
sweep runs is a choice; Anthropic's runs nightly.[^anthropic-review]

## Why it works

Standards bodies and journals already work this way. ISO's final draft stage: comments are "noted for future
consideration", and "Technical changes to an approved FDIS are not allowed" (secondhand). The journal norm: no new major
issues in later rounds except problems "your changes created, or something serious they missed the first time"
(secondhand).[^research-late] The two exceptions match this idea: problems the change created are caught by
[Did the fix break anything?](did-the-fix-break-anything.md), and serious misses by the Blocker exit.

It also keeps one goal per round. The rounds after discovery check repairs; they are not new discovery.[^research-plugin]

## Other options and limits

- **Every new finding blocks.** The loop re-finds old problems round after round; one pull request ran "more than fifty
  rounds".[^anthropic-review]
- **Drop late finds.** Real problems are lost; Anthropic keeps a nightly sweep for exactly these.[^anthropic-review]
- **Limits of this idea:** "A late real Blocker ships unless the exception is used".[^research-late] And freezing the list
  means "A real old problem missed in round 1 is not found by the loop".[^research-freeze]

## In practice

In the author's review-plugin design, each round's reviewers were given the earlier reports and judged against
everything raised before. New findings stayed at 29, 23 and 25 over three rounds, and because the round-1 version
was overwritten, nobody could say how many of the round-3 findings sat on text that never changed.[^rounds-show] The
author's rule since 2026-12-02: "late finds noted".[^decisions] The full story is in
[Three review rounds of the review-plugin design](three-review-rounds.md).

## Related

Each line below is our own summary of that note.

- **[Find once, widely](find-once-widely.md):** the broad first round that late finds were missed by.
- **[Did the fix break anything?](did-the-fix-break-anything.md):** new findings on changed text, which do count.
- **[Evidence before verdict](evidence-before-verdict.md):** the check a late Blocker needs before it may block.
- **[Set the pass bar first](pass-bar-first.md):** the bar says which severities block, before any late find arrives.

[^anthropic-review]: How the Claude Code team does code review (Anthropic), [excerpt](../references/reviewing-work/anthropic-code-review.md)
[^heard]: Heard 2022, Let's stop (usually) with the second round of review, [excerpt](../references/reviewing-work/heard-2022-second-round.md)
[^research-plugin]: Author's research notes on reviewing agent work, [What it means for a review plugin](../references/study-notes/reviewing-agent-work-research.md#what-it-means-for-a-review-plugin)
[^rounds-design]: Author's design notes for the review plugin, [The loop as designed in round 3](../references/study-notes/review-plugin-rounds.md#the-loop-as-designed-in-round-3)
[^research-late]: Author's research notes on reviewing agent work, [Late finds in standards and journals](../references/study-notes/reviewing-agent-work-research.md#late-finds-in-standards-and-journals)
[^research-freeze]: Author's research notes on reviewing agent work, [Freezing the finding list](../references/study-notes/reviewing-agent-work-research.md#freezing-the-finding-list)
[^rounds-show]: Author's design notes for the review plugin, [What the numbers show](../references/study-notes/review-plugin-rounds.md#what-the-numbers-show)
[^decisions]: Author's design notes for the review plugin, [The author's decisions](../references/study-notes/review-plugin-rounds.md#the-authors-decisions)
