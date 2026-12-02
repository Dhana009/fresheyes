---
type: Reference
title: "Excerpt: If It's Not Buggy, Don't Fix It (Wang-Lin, Isopoussu, Mahon, 2026)"
description: "Use when checking what the reviewing-work ideas cite about repeated fixing damaging correct code and looping. Quotes and the repair and damage rates per model and edit style."
tags: [reference, reviewing-work, bug-fixing, damage, oscillation, cycles]
generated: { by: "claude-code/claude-opus-5-5", at: "2026-12-02T18:00:00Z" }
sources:
  - id: original
    resource: https://arxiv.org/html/2609.10123v1
    title: "If It's Not Buggy, Don't Fix It: On the Dynamics of Iterative Bug-fixing with LLMs (Xietao Wang-Lin, Anton Isopoussu, Louis Mahon; arXiv 2609.10123, 2026). CC BY 4.0"
---

# Excerpt: If It's Not Buggy, Don't Fix It (Wang-Lin, Isopoussu, Mahon, 2026)

Short quotes from an arXiv paper, fetched 2026-12-02; the abstract page shows CC BY 4.0.

## Setup

Gemini 2.5 Flash-Lite and Qwen2.5-7B-Instruct; 20 CodeContests+ problems × 40 C++ submissions; up to 100 turns; no history between steps; whole-file edits or search/replace blocks (SRBs).

## Findings

> "the rate of repair of buggy programs is less than that of the damage to correct programs"

> "LLMs are overeager to find (pseudo-)bugs, causing correct programs to fail"

> "the same changes are added and removed again ad infinitum"

> "SRBs induce significantly more cycles than whole-edits"

> For SRBs, "the damage rate is substantially higher than the repair rate"; for whole-file edits, "the two are similar."

## Repair and damage rates

Repair α / damage β, starting from correct code, temperature 0:

| Model and edit style | Repair α | Damage β |
|---|---|---|
| Gemini, search/replace | 0.062 | 0.293 |
| Gemini, whole file | 0.040 | 0.165 |
| Qwen, search/replace | 0.041 | 0.424 |
| Qwen, whole file | 0.016 | 0.099 |

Chains were stopped when a state repeated.
