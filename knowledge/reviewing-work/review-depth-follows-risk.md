---
type: Idea
title: "Review depth follows risk"
description: "Use when deciding how deep a review should go, such as a quick look or several reviewers over several rounds. Pick the level by risk, not size: how far a mistake would spread, how long the work lives and who relies on it; when unsure, go one level up; fix a minimum for the areas that matter most, because judgment made fresh each time collapses under pressure; and count afterwards whether the level was right."
tags: [reviewing-work, review-depth, risk, levels, light-medium-strong, cost]
x-unfold-questions:
  - "How deep should this review be?"
  - "Does every piece of work need the full review with several reviewers?"
  - "Should a big change get a deeper review than a small one?"
  - "When should an agent pick a light review and when a strong one?"
  - "How do I stop wasting money on reviews that find nothing?"
  - "How do I know whether the review level we picked was right?"
generated: { by: "claude-code/claude-opus-5-5", at: "2026-12-03T03:00:00Z" }
sources:
  - id: research
    resource: /references/study-notes/review-depth-research.md
    title: "Author's research on review depth and when to review (vendor sources marked)"
---

**Everyday example** (our own): a doctor does not run every test on every patient. A cough gets a look and a listen;
chest pain gets the full workup at once, however small it seems, and "not sure" means more tests, not fewer.

## Problem

One review depth for all work wastes effort on safe work and is too thin for risky work. Size is a poor guide: at Qodo,
"size is rarely what determines whether a review is hard", and a "thousand-line mechanical rename frequently went to
Deep" (vendor).[^research] Choosing anew each time does not hold either: "a tier that depends on per-PR judgment
collapses back into one process under pressure" (Pyor, vendor).[^research]

## Solution

1. **Have levels.** For example light (one reviewer, one pass), medium (the default) and strong (several perspectives,
   several runs). Qodo runs Fast, Balanced (the default) and Deep (vendor).[^research]
2. **Pick by risk, not size.** How far a mistake would spread, how long the work will live, and who relies on it. "A
   change scores high on any one of these and the rigor should rise" (Pyor, vendor).[^research]
3. **Unsure means up.** "Uncertainty should produce a more capable review, not a lighter one" (Qodo, vendor).[^research]
4. **Fix the minimum for what matters most, by rule.** For example, auth, payments, user data and migrations always get
   the top tier. "anyone can bump a PR up a tier on suspicion, and nobody can bump one down without the owner" (Pyor,
   vendor).[^research]
5. **Count whether the level was right.** A strong review that finds nothing blocking was probably too high. A problem a
   later review finds on lines an earlier light review saw unchanged means it was too low.

## Why it works

Choosing the depth saves cost without losing what is found: Qodo's automatic choice matched the fixed default's F1
"while reducing model cost by 21%, token usage by 30%, and average runtime by 27%" (vendor, its own repositories).[^research]
Older inspection studies found that changing how a review is run changed its cost a lot and the defects found little.[^research]

## Other options and limits

- **One level for everything.** Simple, but it pays strong-review costs on safe work, or gives risky work a light look.
- **A model picks the level.** Qodo's first single-prompt router "scored about 4% below the fixed Balanced baseline". Its
  working version combines "a lightweight language model classifier with deterministic guardrails".[^research]
- **Limits of this idea:** the evidence on levels is vendor practice and opinion, not controlled studies. Counting
  "missed" sees only problems a later review finds.

## In practice

fresheyes v0.2 (2026-12-03) has light, medium and strong levels. The agent picks one by risk, settings can fix a
minimum, and the person can be asked to confirm. Each review logs its level, its cost and what it found, and a weekly
report counts over-picked and missed levels next to its decision rules.

## Related

- **[Set the pass bar first](pass-bar-first.md):** the level sets how deep the review goes; the pass bar sets what blocks.
- **[Fresh reviewers](fresh-reviewers.md):** at every level, the reviewers start fresh.
- **[Act on the count](../knowing-it-works/act-on-the-count.md):** the levels are counted only so the rules can change.

[^research]: Author's research on review depth and when to review, [excerpt](/references/study-notes/review-depth-research.md)
