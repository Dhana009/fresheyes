---
type: Reference
title: "Excerpt: Failure as a Process: An Anatomy of CLI Coding Agent Trajectories (Zhao et al., 2026)"
description: "Use when checking what the reviewing-work ideas cite about why repeated repairs fail. Quotes of findings 5 to 10: most decisive errors are wrong beliefs (57.9%), false premises are the largest trigger (30.7%), repairing the wrong cause is 39% of wasted execution, and successful recoveries are short (median 5 against 12 steps)."
tags: [reference, reviewing-work, failed-repair, root-cause, false-premise, coding-agents]
generated: { by: "claude-code/claude-opus-5-5", at: "2026-12-02T18:00:00Z" }
sources:
  - id: original
    resource: https://arxiv.org/abs/2607.09510
    title: "Failure as a Process: An Anatomy of CLI Coding Agent Trajectories (Xiangxin Zhao, Han Li, Shuaiting Li, Tianyi Zhao, Earl T. Barr, Federica Sarro, He Ye; arXiv 2607.09510, 2026). CC BY 4.0"
---

# Excerpt: Failure as a Process: An Anatomy of CLI Coding Agent Trajectories (Zhao et al., 2026)

Quotes from an arXiv paper published under CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/), credited to its authors. The study annotated 1,794 runs of 7 models in 3 agent scaffolds on Terminal-Bench; 1,184 of them failed.

## Finding 5: most decisive errors are wrong beliefs

> "Most decisive errors are epistemic (57.9%) rather than competence-related (32.8%)."

> "Epistemic triggers arise when the information needed to avoid the error is already available but is ignored, forgotten, or misinterpreted."

> "coding agents more frequently fail because they misuse available information than because they are incapable of solving the task."

## Finding 6: false premises

> "False premises are the single largest trigger of decisive errors (30.7%)."

> "Once this assumption is adopted, subsequent reasoning remains internally consistent but is built on an incorrect foundation"

> "Coding agents should therefore explicitly validate critical assumptions"

## Finding 7: failed recoveries keep going

> "Only 18% of failed recoveries terminate immediately; the remaining 82% continue executing without actual progress."

## Finding 8: repairing the wrong cause

> "Repeatedly fixing the wrong cause accounts for 39% of all wasted execution, making it the most costly failed recovery behavior."

> "Repairs the wrong problem accounts for only 24% of failed trajectories but contributes 39% of all wasted execution"

> "Rather than reconsidering its diagnosis, the agent repeatedly applies repairs that are individually plausible but target the wrong underlying cause."

> "Future coding agents should prioritize validating the diagnosed cause before continuing to repair it."

## Finding 10: successful recoveries are short

> "Successful recoveries are much shorter than failed ones (median 5 vs. 12 execution steps)."

> "Once a recovery attempt continues substantially longer than typical successful recovery, the agent should reconsider its diagnosis rather than continue to repair."
