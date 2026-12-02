---
type: Idea
title: "Fresh reviewers"
description: "Use when starting agent reviewers for a piece of work. Each reviewer starts with no chat history, reads only its card (the work, one perspective, its checklist), cannot write, and never sees the writer's reasoning, because a model goes easy on work in its own earlier turn and agents grading their own work skew positive."
tags: [reviewing-work, fresh-context, goldfish, elephant-goldfish, self-attribution, subagent, reviewer, independence]
x-unfold-questions:
  - "What should a reviewer agent be given, and what should it not see?"
  - "Can I let the agent that wrote the code also review it in the same chat?"
  - "My reviewer subagent approves everything the writer did; why?"
  - "Should the reviewer see the writer's explanation of its choices?"
  - "What is the Elephant-Goldfish model, or a zero-context reviewer?"
  - "What is the difference between a subagent that shares the conversation and a reviewer in a fresh session?"
  - "What is self-attribution bias in AI monitors?"
  - "Why do agents praise their own work even when it is mediocre?"
  - "Does using reviewers from a different model family help?"
  - "Should a goldfish reviewer get read-only tools and a fresh empty folder?"
generated: { by: "claude-code/claude-opus-5-5", at: "2026-12-02T18:00:00Z" }
sources:
  - id: egm
    resource: ../references/reviewing-work/egm-elephant-goldfish.md
    title: "Elephant-Goldfish Model plugin (Google, Apache-2.0) and its founding article (Dave Rensin, 2026), as kept in the bank's excerpt"
  - id: selfattr
    resource: ../references/reviewing-work/khullar-2026-self-attribution-bias.md
    title: "Self-Attribution Bias: When AI Monitors Go Easy on Themselves (Khullar et al., arXiv 2603.04582), abstract, as kept in the bank's excerpt. CC BY 4.0"
  - id: harness
    resource: ../references/reviewing-work/anthropic-harness-design.md
    title: "Harness design for long-running application development (Anthropic Engineering), as kept in the bank's excerpt. Anthropic, all rights reserved; short quotes; vendor"
  - id: research-judges
    resource: ../references/study-notes/reviewing-agent-work-research.md
    title: "Author's research notes on reviewing agent work: the section Reviewers and judges (secondhand claims marked)"
  - id: kim-khashabi
    resource: ../references/reviewing-work/kim-khashabi-2025-rebuttal.md
    title: "Challenging the Evaluator: LLM Sycophancy Under User Rebuttal (Kim and Khashabi, arXiv 2509.16533), abstract, as kept in the bank's excerpt. CC BY 4.0"
  - id: rounds-design
    resource: ../references/study-notes/review-plugin-rounds.md
    title: "Author's design notes for the review plugin: the section The loop as designed in round 3"
  - id: song
    resource: ../references/reviewing-work/song-2026-cross-context-review.md
    title: "Cross-Context Review (Tae-Eun Song, arXiv 2603.12123), abstract, as kept in the bank's excerpt. CC BY 4.0"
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

**Everyday example** (Google's Elephant-Goldfish Model, as the author's research note puts it): an architect draws
the house plan (the elephant); then three strangers who never heard the conversation read only the plan. If they cannot
explain it back, the plan is unclear; if they find a missing staircase, it is fixed on paper, not after the walls are
up.[^egm]

## Problem

A reviewer that shares the writer's context goes easy on the work.

- **Self-attribution bias.** "We define self-attribution bias as the tendency of a model to evaluate an action as more
  correct or less risky" when the action is its own. Monitors "fail to report high-risk or low-correctness actions more
  often when evaluation follows a previous assistant turn" than when "the same action is evaluated in a new context
  presented in a user turn". The abstract gives no number.[^selfattr]
- **Agents grading their own work skew positive.** "When asked to evaluate work they've produced, agents tend to respond
  by confidently praising the work—even when, to a human observer, the quality is obviously mediocre."[^harness]
- **The writer's reasoning persuades.** No study tests leaking the writer's reasoning into a reviewer's brief directly;
  indirectly, detailed reasoning persuades even when its conclusion is wrong.[^research-judges] [^kim-khashabi]
- The founding article of the Elephant-Goldfish Model: "AI models are eager to please… build very strict
  guardrails".[^egm]

## Solution

1. **No chat history.** Goldfish reviewers are "stateless, zero-context sessions used strictly to validate
   specifications"; they "read only the draft spec and live source code, without conversational bias."[^egm] In the
   author's design, each reviewer runs as a new process in "a fresh empty folder outside the project".[^rounds-design]
2. **Only its card.** Code writes one card per perspective; "The work is the only author text on it; the request comes
   from captured sources".[^rounds-design] So the writer's reasoning never reaches the reviewer.
3. **One perspective each.** Google's kit has reviewer personas such as Design Critic, Naive Reader, Tech Lead and Zoom
   Out Architect.[^egm]
4. **Read-only.** Reviewers run with read-only tools and write nothing; their answers go to the controller.[^rounds-design]
5. **Tune the reviewer to be sceptical, and calibrate it.** "tuning a standalone evaluator to be skeptical turns out to
   be far more tractable than making a generator critical of its own work"; Anthropic calibrated its evaluator "using
   few-shot examples with detailed score breakdowns".[^harness]

## Why it works

Separating the doer from the judge removes the "this is mine" frame. Anthropic: "Separating the agent doing the work from
the agent judging it proves to be a strong lever to address this issue."[^harness] A second review in a fresh session
scored F1 28.6% against 21.7% for a second review in the same session.[^song] Google's kit is in daily use: "Thousands of
Googlers use this plugin every day to ship production Google code", though it publishes no quality or speed
figures.[^egm]

## Other options and limits

- **Review again in the same session.** A repeated self-review in the same session scored lowest in the
  cross-context study (F1 21.7%); a single same-session review scored 27.1%, not significantly below the fresh session
  (p = 0.26). See [Repair in a fresh session](repair-in-a-fresh-session.md).[^song]
- **A subagent that shares context.** A context-aware subagent review scored 23.8%, not significantly below the fresh
  session (p = 0.057).[^song]
- **Reviewers from another model family.** Different models are still wrong together: pairs "agree on average about 60%
  of the time when both models are incorrect", where chance gives 1/3.[^kim-correlated] Cross-family review "can catch
  correlated blind spots that same-family review misses".[^refute]
- **Limits of this idea:** a fresh reviewer is still a model: "the evaluator is still an LLM that is inclined to be
  generous towards LLM-generated outputs".[^harness] A reviewer without the writer's context can flag things that are
  fine; most sampled false positives in one benchmark traced to missing context (secondhand).[^research-judges] And
  Google's kit is advice, not a lock: it describes no hooks.[^egm]

## In practice

The author's review-plugin design was itself reviewed by five fresh Elephant-Goldfish reviewers in each of three rounds,
given the design, the asks, the research and two rule files.[^rounds-numbers] The design keeps the split: reviewers are
separate processes with read-only tools, the card holds only the work and the captured request, and the cause finder is
also fresh "because an agent grading its own work skews positive".[^rounds-design] The full story is in
[Three review rounds of the review-plugin design](three-review-rounds.md).

## Related

Each line below is our own summary of that note.

- **[Repair in a fresh session](repair-in-a-fresh-session.md):** the same rule for checking fixes.
- **[Evidence before verdict](evidence-before-verdict.md):** what a fresh reviewer's finding must carry.
- **[Find once, widely](find-once-widely.md):** several fresh runs per perspective, merged into one list.
- **Review (a page in another topic of the knowledge bank, not shipped):** how a human reviewer reads a change; a fresh agent reviewer gets the same
  order through its card.

[^egm]: The Elephant-Goldfish Model (Google), [excerpt](../references/reviewing-work/egm-elephant-goldfish.md)
[^selfattr]: Khullar et al. 2026, Self-Attribution Bias, [excerpt](../references/reviewing-work/khullar-2026-self-attribution-bias.md)
[^harness]: Harness design for long-running application development (Anthropic), [excerpt](../references/reviewing-work/anthropic-harness-design.md)
[^research-judges]: Author's research notes on reviewing agent work, [Reviewers and judges](../references/study-notes/reviewing-agent-work-research.md#reviewers-and-judges)
[^kim-khashabi]: Kim and Khashabi 2025, Challenging the Evaluator, [excerpt](../references/reviewing-work/kim-khashabi-2025-rebuttal.md)
[^rounds-design]: Author's design notes for the review plugin, [The loop as designed in round 3](../references/study-notes/review-plugin-rounds.md#the-loop-as-designed-in-round-3)
[^song]: Song 2026, Cross-Context Review, [excerpt](../references/reviewing-work/song-2026-cross-context-review.md)
[^kim-correlated]: Kim et al. 2025, Correlated Errors in Large Language Models, [excerpt](../references/reviewing-work/kim-2025-correlated-errors.md)
[^refute]: Agarwal 2026, Refute-or-Promote, [excerpt](../references/reviewing-work/agarwal-2026-refute-or-promote.md)
[^rounds-numbers]: Author's design notes for the review plugin, [The three rounds in numbers](../references/study-notes/review-plugin-rounds.md#the-three-rounds-in-numbers)
