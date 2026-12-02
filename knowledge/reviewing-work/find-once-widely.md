---
type: Idea
title: "Find once, widely"
description: "Use when starting the review of a finished piece of work with agent reviewers. Run one broad discovery round (several fresh runs per perspective, sized to the work), merge their findings in code into one list, and freeze it; later rounds only check repairs, because each reviewer run finds a different part of the problems."
tags: [reviewing-work, discovery, multiple-runs, pooling, frozen-list, deduplication, review-loop, sampling]
x-unfold-questions:
  - "What does find once, widely mean for an AI review?"
  - "How many reviewer agents should I launch on a finished design, and how do I combine what they say?"
  - "Every review round my agents report new problems that were there from the start; why?"
  - "Should I run the same reviewer prompt several times, or once?"
  - "What is pooling reviewer runs, or a union of several passes with deduplication?"
  - "Is it better to run one reviewer for many rounds or many reviewers in one round?"
  - "Why freeze the list of findings after the first round instead of adding new ones each round?"
  - "How did Cursor's Bugbot use eight passes with a shuffled diff?"
  - "Can I estimate how many problems are left from how much my reviewers overlap?"
generated: { by: "claude-code/claude-opus-5-5", at: "2026-12-02T18:00:00Z" }
sources:
  - id: anthropic-review
    resource: ../references/reviewing-work/anthropic-code-review.md
    title: "How the Claude Code team does code review (Anthropic, claude.dev), as kept in the bank's excerpt. Anthropic, all rights reserved; short quotes; vendor"
  - id: klishevich
    resource: ../references/reviewing-work/klishevich-2025-determinism.md
    title: "Measuring Determinism in Large Language Models for Software Code Review (Klishevich et al., arXiv 2502.20747), as kept in the bank's excerpt"
  - id: rounds-show
    resource: ../references/study-notes/review-plugin-rounds.md
    title: "Author's design notes for the review plugin: the section What the numbers show"
  - id: decisions
    resource: ../references/study-notes/review-plugin-rounds.md
    title: "Author's design notes for the review plugin: the section The author's decisions"
  - id: cursor
    resource: ../references/reviewing-work/cursor-bugbot.md
    title: "Building a better Bugbot (Jon Kaplan, Cursor, 2026-01-15), as kept in the bank's excerpt. Cursor, all rights reserved; short quotes; vendor"
  - id: rounds-design
    resource: ../references/study-notes/review-plugin-rounds.md
    title: "Author's design notes for the review plugin: the section The loop as designed in round 3"
  - id: research-plugin
    resource: ../references/study-notes/reviewing-agent-work-research.md
    title: "Author's research notes on reviewing agent work: the section What it means for a review plugin"
  - id: research-pooled
    resource: ../references/study-notes/reviewing-agent-work-research.md
    title: "Author's research notes on reviewing agent work: the section Pooled reviewer runs (secondhand claims marked)"
  - id: petersson
    resource: ../references/reviewing-work/petersson-2004-capture-recapture.md
    title: "Capture-Recapture in Software Inspections after 10 Years Research (Petersson, Thelin, Runeson, Wohlin, 2004), as kept in the bank's excerpt"
  - id: research-freeze
    resource: ../references/study-notes/reviewing-agent-work-research.md
    title: "Author's research notes on reviewing agent work: the section Freezing the finding list"
  - id: kim-correlated
    resource: ../references/reviewing-work/kim-2025-correlated-errors.md
    title: "Correlated Errors in Large Language Models (Kim, Garg, Peng, Garg, arXiv 2506.07962), as kept in the bank's excerpt"
  - id: refute
    resource: ../references/reviewing-work/agarwal-2026-refute-or-promote.md
    title: "Refute-or-Promote (Abhinav Agarwal, arXiv 2604.19049), abstract, as kept in the bank's excerpt. CC BY 4.0"
  - id: rounds-numbers
    resource: ../references/study-notes/review-plugin-rounds.md
    title: "Author's design notes for the review plugin: the section The three rounds in numbers"
---

**Everyday example** (our own): a search party for a lost dog. Send several people across the whole park at once
and pin every sighting on one map, rather than sending one person back each evening who keeps "finding" spots that were
there all along.

## Problem

Each reviewer run finds only some of the problems, and a different some each time. When Anthropic ran git blame on
what its code-review agent kept flagging, "about 59% of it was code that had been there since the reviewer's first
pass. The reviewer was rarely finding new bugs, it was finding a few more old ones each round." One pull request "went
through more than fifty rounds of review and fixes overnight before its author stopped it."[^anthropic-review]

The same reviewer on the same code does not answer the same way twice. Four models each reviewed 70 Java commits, every
prompt run five times at temperature zero (21,000 responses): "even with temperature minimized, LLM responses varied to
different degrees". On the fifth question, consistency ran from 0.53 (GPT-4o mini) to 1.00 (Llama 3.2 90B); human raters
scored 0.52 to 0.82 across the five questions.[^klishevich]

In the author's own loop, each round started five fresh reviewers: "If one round of five catches part of the problems,
the next five catch a partly different part, and the 'new' findings are partly old ones not caught before."[^rounds-show]

## Solution

Discover once, at the start of the cycle, as widely as the work needs; then freeze what was found.

1. **Start when the work is ready, not on every edit.** The author: "You launch them at a given moment once the work is
   done… launching them should give you some value".[^decisions]
2. **Several fresh runs per perspective.** A perspective is one angle of review, such as design or readability. The
   author's rule: 3 fresh runs per perspective.[^decisions] Cursor's first Bugbot design ran eight bug-finding passes,
   each with a randomized diff order, because "Each pass received a different ordering of the diff, which nudged the
   model toward different lines of reasoning."[^cursor]
3. **Size it to the work.** How many reviewers "depends on the amount of work you are doing".[^decisions] Anthropic:
   several rounds by default "can be worthwhile on a risky change, but not on every PR."[^anthropic-review]
4. **Merge in code into one list.** Remove duplicates, sort by severity, and mark a finding pre-existing when its quote
   was already in the cycle's first snapshot.[^rounds-design] Treat agreement as signal: "When several passes
   independently flagged the same issue, we treated it as a stronger signal that the bug was real"; Cursor dropped bugs
   flagged by one pass only and ran a validator model against false positives.[^cursor]
5. **Freeze the list.** "Freeze the finding list at the end of discovery. Each later round answers one question per
   frozen finding: resolved or not, with the changed lines quoted."[^research-plugin] Anthropic: "No repeats of findings
   already posted"; Cursor: "Dedupe against bugs posted from previous runs".[^anthropic-review] [^cursor]

## Why it works

Pooling runs catches more than any one run, with falling returns. A search summary reported that 3 runs caught about
three-quarters of a 10-run union and 5 runs about 86%; these numbers are secondhand and unconfirmed (the paper they were
attributed to is about another subject). Pooling all runs of one model gave 26.7% recall, above its best single run
(also secondhand).[^research-pooled] Cursor, using several passes and later a fully agentic design, raised Bugbot's
resolution rate "from 52% to over 70%" over 40 experiments; the post says the largest gains came when it "switched
Bugbot to a fully agentic design".[^cursor]

Freezing stops the loop from re-discovering. Anthropic's re-review changes (a round cap, diff-only re-review, no repeated
findings) moved pull requests needing five or more rounds from 8.9% to 1.5%, and mean reviews to pass from 2.08 to
1.32.[^anthropic-review]

How much overlap there is between reviewers also says something about what is left. Inspection research has estimated
the faults remaining from reviewer overlap since 1992 ("capture-recapture"); "For four reviewers and more, Mh-JK is the
most preferable model", and "most estimators underestimate".[^petersson]

## Other options and limits

- **One reviewer, many rounds.** Each round finds "a few more old ones".[^anthropic-review]
- **Cost.** Several runs cost several times the tokens; multi-agent systems use about 15 times the tokens of a chat
  (Anthropic, vendor).[^research-pooled]
- **A union collects one-off false findings.** In one security benchmark, 80 of 161 unmatched finding signatures
  appeared in only 1 of 5 runs (secondhand).[^research-pooled] Voting them out cuts noise and some real findings with
  it; "No source gives the recall lost."[^research-freeze]
- **Runs of one model share blind spots.** Pairs of models "agree on average about 60% of the time when both models are
  incorrect", where chance gives 1/3.[^kim-correlated] So an overlap estimate of what is left will be too low; the
  author's notes keep it "as a warning sign only".[^research-plugin] Reviewers from a different model family "can catch
  correlated blind spots that same-family review misses".[^refute]
- **Freezing means some real old problems surface late.** Anthropic still runs review agents "nightly over existing
  code".[^anthropic-review] Such finds are handled by [Late finds are noted](late-finds-noted.md).

## In practice

In the author's review-plugin design, five fresh reviewers reviewed the whole document in each of three rounds. Raw
findings fell (about 95, 70, 55), but new findings after merging duplicates did not (29, 23, 25).[^rounds-numbers] The
author's rule since 2026-12-02: "find once widely (3 fresh runs per perspective, one frozen list)".[^decisions] The full
story is in [Three review rounds of the review-plugin design](three-review-rounds.md).

## Related

Each line below is our own summary of that note.

- **[Set the pass bar first](pass-bar-first.md):** the bar is agreed before discovery starts.
- **[Is it fixed?](is-it-fixed.md):** after discovery, each frozen finding gets only this question.
- **[Did the fix break anything?](did-the-fix-break-anything.md):** the only new discovery after round 1 is on changed
  text.
- **[Fresh reviewers](fresh-reviewers.md):** every run starts with no chat history and only its card.
- **Review (a page in another topic of the knowledge bank, not shipped):** Google's practice of usually one human reviewer per change; agent
  reviewers vary from run to run, so the discovery round uses several.

[^anthropic-review]: How the Claude Code team does code review (Anthropic), [excerpt](../references/reviewing-work/anthropic-code-review.md)
[^klishevich]: Klishevich et al. 2025, Measuring Determinism in LLMs for Code Review, [excerpt](../references/reviewing-work/klishevich-2025-determinism.md)
[^rounds-show]: Author's design notes for the review plugin, [What the numbers show](../references/study-notes/review-plugin-rounds.md#what-the-numbers-show)
[^decisions]: Author's design notes for the review plugin, [The author's decisions](../references/study-notes/review-plugin-rounds.md#the-authors-decisions)
[^cursor]: Building a better Bugbot (Cursor), [excerpt](../references/reviewing-work/cursor-bugbot.md)
[^rounds-design]: Author's design notes for the review plugin, [The loop as designed in round 3](../references/study-notes/review-plugin-rounds.md#the-loop-as-designed-in-round-3)
[^research-plugin]: Author's research notes on reviewing agent work, [What it means for a review plugin](../references/study-notes/reviewing-agent-work-research.md#what-it-means-for-a-review-plugin)
[^research-pooled]: Author's research notes on reviewing agent work, [Pooled reviewer runs](../references/study-notes/reviewing-agent-work-research.md#pooled-reviewer-runs)
[^petersson]: Petersson et al. 2004, Capture-Recapture in Software Inspections, [excerpt](../references/reviewing-work/petersson-2004-capture-recapture.md)
[^research-freeze]: Author's research notes on reviewing agent work, [Freezing the finding list](../references/study-notes/reviewing-agent-work-research.md#freezing-the-finding-list)
[^kim-correlated]: Kim et al. 2025, Correlated Errors in Large Language Models, [excerpt](../references/reviewing-work/kim-2025-correlated-errors.md)
[^refute]: Agarwal 2026, Refute-or-Promote, [excerpt](../references/reviewing-work/agarwal-2026-refute-or-promote.md)
[^rounds-numbers]: Author's design notes for the review plugin, [The three rounds in numbers](../references/study-notes/review-plugin-rounds.md#the-three-rounds-in-numbers)
