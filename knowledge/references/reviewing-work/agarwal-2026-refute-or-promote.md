---
type: Reference
title: "Excerpt: Refute-or-Promote (Agarwal, 2026)"
description: "Use when checking what the reviewing-work ideas cite about reviewers agreeing on a flaw that did not exist. Abstract facts: ten reviewers unanimously endorsed a non-existent padding oracle, killed by one empirical test; the gate dropped about 79% of 171 candidates."
tags: [reference, reviewing-work, multi-agent-review, false-positive, empirical-check]
generated: { by: "claude-code/claude-opus-5-5", at: "2026-12-02T18:00:00Z" }
sources:
  - id: original
    resource: https://arxiv.org/abs/2604.19049
    title: "Refute-or-Promote: An Adversarial Stage-Gated Multi-Agent Review Methodology for High-Precision LLM-Assisted Defect Discovery (Abhinav Agarwal; arXiv 2604.19049, 2026). CC BY 4.0; abstract only; self-reported preprint"
---

# Excerpt: Refute-or-Promote (Agarwal, 2026)

From the abstract of an arXiv paper, fetched 2026-12-02; the page shows CC BY 4.0. Only the abstract was read; a single-author, self-reported preprint.

## Abstract

> "LLM-assisted defect discovery has a precision crisis."

> "ten dedicated reviewers unanimously endorsed a non-existent Bleichenbacher padding oracle in OpenSSL's CMS module"; "it was killed only by a single empirical test" (as quoted in the author's research notes from the same abstract). Because of it, the author made empirical verification mandatory.

The method (paraphrase of the abstract) pairs candidate generation with reviewers who try to disprove each finding at
every gate, reviewers kept isolated from prior context, and a cross-model critic.

Over a 31-day campaign across seven targets, about 79% of 171 candidates were dropped before disclosure; on a 30-candidate subset the prospective kill rate was 83%.

> "cross-family review can catch correlated blind spots that same-family review misses" (as quoted in the author's research notes).

> "No vulnerability was discovered autonomously."
