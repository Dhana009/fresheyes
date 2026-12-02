---
type: Case
title: "Three review rounds of the review-plugin design"
description: "Use when you want a worked example of a review loop that did not converge, and of the rules that came from it. Five fresh agent reviewers reviewed the author's review-plugin design three times, with a full rewrite between rounds: the design grew 75% in one rewrite, Blockers fell from 8 to 2 but new findings stayed at 29, 23 and 25, and the author set a new loop order from the research."
tags: [case, reviewing-work, review-loop, elephant-goldfish, convergence, review-plugin]
x-unfold-questions:
  - "Is there a real example of an agent review loop that kept finding new problems?"
  - "What happened when five fresh reviewers reviewed the same design three times?"
  - "How much did the design grow between review rounds, and what did that do to the findings?"
  - "Why did the second round still find thirteen of the first round's problems open?"
  - "What wrong assumptions did the cause finder name after round two?"
  - "Why could nobody tell which round-three findings sat on old text?"
  - "What loop order did the author choose after the three rounds?"
  - "Did writing down the causes remove the repeated findings?"
  - "What does the review-plugin case show about rewriting a whole document between rounds?"
generated: { by: "claude-code/claude-opus-5-5", at: "2026-12-02T18:00:00Z" }
sources:
  - id: rounds-numbers
    resource: ../references/study-notes/review-plugin-rounds.md
    title: "Author's design notes for the review plugin: the section The three rounds in numbers"
  - id: decisions
    resource: ../references/study-notes/review-plugin-rounds.md
    title: "Author's design notes for the review plugin: the section The author's decisions"
  - id: egm
    resource: ../references/reviewing-work/egm-elephant-goldfish.md
    title: "Elephant-Goldfish Model plugin (Google, Apache-2.0) and its founding article (Dave Rensin, 2026), as kept in the bank's excerpt"
  - id: why-research
    resource: ../references/study-notes/review-plugin-rounds.md
    title: "Author's design notes for the review plugin: the section Why the author asked for the research"
  - id: rounds-causes
    resource: ../references/study-notes/review-plugin-rounds.md
    title: "Author's design notes for the review plugin: the section The causes after round 2"
  - id: rounds-show
    resource: ../references/study-notes/review-plugin-rounds.md
    title: "Author's design notes for the review plugin: the section What the numbers show"
---

**In one line:** a design for a review plugin was itself reviewed three times by five fresh agent reviewers, with
the whole document rewritten between rounds; the numbers show a loop that converged on the serious problems but not on
the total, and the author's new loop order came from finding out why.[^rounds-numbers] [^decisions]

## The situation

The author is designing a review plugin built on Google's Elephant-Goldfish Model: one writing session (the elephant)
and fresh reviewers with no chat history (the goldfish), each with one perspective.[^rounds-numbers] [^egm] A writing
agent drafted the design. Five fresh reviewers reviewed it, round after round, and between rounds the writing agent
rewrote the whole document.[^rounds-numbers] The author asked for research when it became clear the rounds were not
ending: "Each round fixes some and adds some more. That is the actual problem".[^why-research]

## What was done

| | Round 1 | Round 2 | Round 3 |
|---|---|---|---|
| Design length | 235 lines | 411 lines (+75%) | 441 lines (+7%) |
| Raw findings (before merging duplicates) | about 95 | about 70 | about 55 |
| Earlier findings resolved | – | 16 of 29 (55%) | 10 of 36 (28%) |
| Earlier findings still open | – | 13 (12 of them "partly") | 26 |
| New findings (Blocker / Major / Nit) | 29 (8 / 14 / 7) | 23 (2 / 12 / 9) | 25 (2 / 14 / 9) |
| What the reviewers were given | design, asks, research, 2 rule files | + the round-1 report | + the causes, the round-1 and round-2 reports |

The table is from the author's design notes.[^rounds-numbers]

After round 2, by the design's own rule, no round 3 ran until the cause was written. A fresh, read-only cause finder
named four wrong assumptions (R1 to R4), each with a check or a question for the author; the writing agent accepted
all four (the fourth waiting on the author's answer), and the next version was "rewritten from those
four".[^rounds-causes] The habit behind all four: "each finding was answered with a
sentence at the spot it named, so the named part was fixed and the part next to it was not (12 of the 13 are
'partly')."[^rounds-causes]

## What happened

- "Raw findings fell (95 → 70 → 55) and Blockers fell (8 → 2 → 2), but new deduplicated findings did not (29 → 23 → 25).
  The loop was converging on the most serious problems and not on the total count."[^rounds-show]
- "The document grew by 75% in one rewrite. Every new line is new ground to review." "Answering a finding often meant
  adding a table, a state machine or a threat model, each of which the next round reviewed for the first
  time."[^rounds-show]
- "In round 3, 0 of the 4 written causes were fully removed."[^rounds-show]
- "Nobody can now say how many round-3 findings sit on rewritten text and how many on text that never changed. The
  round-1 version was overwritten, so there is no diff."[^rounds-show]
- The research notes' reading, which cannot be measured without the round-1 snapshot: "If one round of five catches
  part of the problems, the next five catch a partly different part, and the 'new' findings are partly old ones not
  caught before."[^rounds-show]
- The author's decision, 2026-12-02: "The review loop: set the pass bar, find once widely (3 fresh runs per perspective,
  one frozen list), then after fixes ask only "is it fixed?" and "did the fix break anything?"; late finds noted; a fix
  failing twice goes to the cause finder; 3 rounds, then" the author. The author's words: "got it clear".[^decisions]
- Still open: how many round-3 findings sat on unchanged text cannot be counted, because the round-1 snapshot was
  overwritten.[^rounds-show]

## Ideas it shows

- **[Set the pass bar first](pass-bar-first.md):** each round judged against more than the round before, and new
  findings did not keep falling (29, 23, 25).[^rounds-show]
- **[Find once, widely](find-once-widely.md):** the notes' reading is that each round's five fresh reviewers found a
  partly different part of the problems.[^rounds-show]
- **[Is it fixed?](is-it-fixed.md):** 12 of 13 repeats were "partly" fixed at the named spot.[^rounds-causes]
- **[Did the fix break anything?](did-the-fix-break-anything.md):** with no snapshot, new and old ground could not be told
  apart.[^rounds-show]
- **[Late finds are noted](late-finds-noted.md):** nobody could tell which round-3 findings sat on text that never
  changed.[^rounds-show]
- **[Fixes add new ground](fixes-add-surface.md):** 235 to 411 lines in one rewrite.[^rounds-numbers]
- **[A failed repair goes to the cause](failed-repair-to-cause.md):** the cause finder named four wrong assumptions after
  round 2.[^rounds-causes]
- **[Round cap, then step back](round-cap-step-back.md):** the new loop ends at three rounds and hands over to the
  author.[^decisions]
- **[Fresh reviewers](fresh-reviewers.md):** every round used five fresh Elephant-Goldfish reviewers.[^rounds-numbers]

[^rounds-numbers]: Author's design notes for the review plugin, [The three rounds in numbers](../references/study-notes/review-plugin-rounds.md#the-three-rounds-in-numbers)
[^decisions]: Author's design notes for the review plugin, [The author's decisions](../references/study-notes/review-plugin-rounds.md#the-authors-decisions)
[^egm]: The Elephant-Goldfish Model (Google), [excerpt](../references/reviewing-work/egm-elephant-goldfish.md)
[^why-research]: Author's design notes for the review plugin, [Why the author asked for the research](../references/study-notes/review-plugin-rounds.md#why-the-author-asked-for-the-research)
[^rounds-causes]: Author's design notes for the review plugin, [The causes after round 2](../references/study-notes/review-plugin-rounds.md#the-causes-after-round-2)
[^rounds-show]: Author's design notes for the review plugin, [What the numbers show](../references/study-notes/review-plugin-rounds.md#what-the-numbers-show)
