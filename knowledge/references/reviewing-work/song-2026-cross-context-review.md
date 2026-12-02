---
type: Reference
title: "Excerpt: Cross-Context Review (Song, 2026)"
description: "Use when checking what the reviewing-work ideas cite about reviewing in a fresh session. Abstract figures: a second review in a fresh session scored F1 28.6% against 21.7% for a second review in the same session."
tags: [reference, reviewing-work, fresh-session, self-review, cross-context-review]
generated: { by: "claude-code/claude-opus-5-5", at: "2026-12-02T18:00:00Z" }
sources:
  - id: original
    resource: https://arxiv.org/abs/2603.12123
    title: "Cross-Context Review: Improving LLM Output Quality by Separating Production and Review Sessions (Tae-Eun Song; arXiv 2603.12123, 2026). CC BY 4.0; abstract only"
---

# Excerpt: Cross-Context Review (Song, 2026)

From the abstract of an arXiv paper, fetched 2026-12-02 and rechecked the same day; the page shows CC BY 4.0. Only the abstract was read. Single author.

## Setup

30 artifacts (code, technical writing, presentation scripts) with 150 injected errors; four conditions: same-session self-review (SR), repeated self-review in the same session (SR2), context-aware subagent review (SA), and cross-context review (CCR) in "a fresh session with no access to the production conversation history".

## Results

CCR F1 28.6% against SR2 21.7% (paired t, p < 0.001; Holm-adjusted p = 0.004 over three runs). SA 23.8% (p = 0.057) and SR 27.1% (p = 0.26), not significant.

> "The central result is that a second review helps only when it happens in a fresh session."

> "CCR needs no infrastructure and costs one extra session."

Version 2 note: "the first version's advantages over these two baselines came from run 1."
