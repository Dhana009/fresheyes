---
type: Idea
title: "Repair in a fresh session"
description: "Use when review findings need fixing or a fix needs checking, and the easy move is to resume the session that wrote the work. Review and repair checks run in a fresh session with no access to the writing conversation, and use outside feedback such as a test where one exists, because a model misses its own errors and self-correction without outside feedback makes answers worse."
tags: [reviewing-work, fresh-session, self-correction, blind-spot, cross-context-review, outside-feedback, review-loop]
x-unfold-questions:
  - "Should I resume the writing session to fix review findings, or start a new one?"
  - "I asked the same agent to review and fix its own work and it made it worse; why?"
  - "My agent keeps saying its fixes are correct but the reviewer disagrees; what is going on?"
  - "Does a second review in the same session catch fewer errors than one in a fresh session?"
  - "What is cross-context review, or the self-correction blind spot?"
  - "What is the difference between self-correction and correction with outside feedback such as tests?"
  - "Why does a model fix an error it is shown as someone else's but not the same error as its own?"
  - "How much better is a review done in a new session than one done in the same conversation?"
  - "Does asking a model to check its own answer again improve it?"
  - "What counts as outside feedback for an agent fixing its work?"
generated: { by: "claude-code/claude-opus-5-5", at: "2026-12-02T18:00:00Z" }
sources:
  - id: research-exam
    resource: ../references/study-notes/reviewing-agent-work-research.md
    title: "Author's research notes on reviewing agent work: the section Marking an exam (the notes' everyday picture)"
  - id: huang
    resource: ../references/reviewing-work/huang-2023-self-correct.md
    title: "Large Language Models Cannot Self-Correct Reasoning Yet (Huang et al., arXiv 2310.01798), as kept in the bank's excerpt"
  - id: tsui
    resource: ../references/reviewing-work/tsui-2025-self-correction-blind-spot.md
    title: "Self-Correction Bench (Ken Tsui, arXiv 2507.02778), abstract, as kept in the bank's excerpt. CC BY 4.0"
  - id: song
    resource: ../references/reviewing-work/song-2026-cross-context-review.md
    title: "Cross-Context Review (Tae-Eun Song, arXiv 2603.12123), abstract, as kept in the bank's excerpt. CC BY 4.0"
  - id: olausson
    resource: ../references/reviewing-work/olausson-2024-self-repair.md
    title: "Is Self-Repair a Silver Bullet for Code Generation? (Olausson et al., arXiv 2306.09896), abstract, as kept in the bank's excerpt"
  - id: research-plugin
    resource: ../references/study-notes/reviewing-agent-work-research.md
    title: "Author's research notes on reviewing agent work: the section What it means for a review plugin"
  - id: rounds-design
    resource: ../references/study-notes/review-plugin-rounds.md
    title: "Author's design notes for the review plugin: the section The loop as designed in round 3"
  - id: harness
    resource: ../references/reviewing-work/anthropic-harness-design.md
    title: "Harness design for long-running application development (Anthropic Engineering), as kept in the bank's excerpt. Anthropic, all rights reserved; short quotes; vendor"
  - id: rounds-show
    resource: ../references/study-notes/review-plugin-rounds.md
    title: "Author's design notes for the review plugin: the section What the numbers show"
  - id: research-judges
    resource: ../references/study-notes/reviewing-agent-work-research.md
    title: "Author's research notes on reviewing agent work: the section Reviewers and judges (secondhand claims marked)"
  - id: cause-rule
    resource: ../references/study-notes/review-plugin-rounds.md
    title: "Author's design notes for the review plugin: the section The cause rule in the document-review tool (its decision 0009)"
---

**Everyday example** (the research notes' own picture): marking an exam. "A student who marks their own paper
gives full marks. A teacher with the answer key locked in a drawer does not".[^research-exam]

## Problem

A model is a poor judge of its own work, and a session that wrote the work reads it as its own.

- **Self-correction alone makes answers worse.** "LLMs struggle to self-correct their responses without external
  feedback, and at times, their performance even degrades after self-correction." GPT-4 on GSM8K fell from 95.5 to 91.5
  after one self-correction round and to 89.0 after two. Gains reported elsewhere came from oracle labels, and "the
  improvements vanish when oracle labels are not available."[^huang]
- **A model fixes an error shown as someone else's, but not the same error as its own.** Across 14 open-source models,
  a "64.5% Self-Correction Blind Spot": "models correct external errors but fail on identical internal ones".[^tsui]
- **A second review in the same session adds little.** With 30 artifacts (code, technical writing and presentation scripts) and 150 planted errors, a second review in the
  same session scored F1 21.7%, against 28.6% for a review in "a fresh session with no access to the production
  conversation history".[^song]
- **Self-repair is limited by the model's feedback on its own work.** "self-repair is bottlenecked by the model's ability
  to provide feedback on its own code"; its gains "are often modest… and are sometimes not present at all".[^olausson]

## Solution

1. **Never resume the writer's session to review or to self-fix.** "Check repairs in fresh sessions; never resume the
   writer's session to review or self-fix."[^research-plugin]
2. **Give the fresh session only what its job needs.** The repair checker gets only its finding and the old and new text
   of its place; reviewers run in "a fresh empty folder outside the project".[^rounds-design]
3. **Use outside feedback where it exists:** a test, a run, or a different checker. Without it, self-correction fell;
   the gains other studies reported came from oracle labels (answers from outside the model), and "the improvements
   vanish when oracle labels are not available."[^huang]
4. **The fix itself may be made by the writer, but its check is fresh.** The writer edits the work; a fresh checker
   answers whether it is fixed (see [Is it fixed?](is-it-fixed.md)).[^rounds-design]

## Why it works

A fresh session removes the "this is mine" frame. The blind-spot study injected "the same error as either an external
(user-attributed) or internal (model-attributed) error", and only the framing changed the result.[^tsui] The
cross-context review paper's own summary: "a second review helps only when it happens in a fresh session", and it "needs
no infrastructure and costs one extra session."[^song] Anthropic found the same with agents grading their own work:
"tuning a standalone evaluator to be skeptical turns out to be far more tractable than making a generator critical of
its own work".[^harness]

## Other options and limits

- **Resume the writer's session and ask it to fix and check.** The author's notes explain why this did not work: "The
  resumed session reads the work as its own (blind spot, self-attribution bias), has no outside check, and its
  explanation of what went wrong is the weak link." No record of that attempt was found; the explanation comes from the
  literature.[^rounds-show]
- **Append "Wait" to the prompt.** It cut the blind spot by 89.3% in the study, without training; the study tested 14
  open-source non-reasoning models.[^tsui]
- **Limits of this idea:** the fresh-session result is from one single-author paper, and its version 2 says "the first
  version's advantages over these two baselines came from run 1" (the subagent and single same-session
  review).[^song] A fresh session lacks the writer's context and can flag things that are fine; most sampled false
  positives in one benchmark traced to the reviewer missing context (secondhand).[^research-judges]

## In practice

In the author's review-plugin design, the fix to this problem is built into the loop: reviewers, repair checkers and the
cause finder each run as a separate fresh process; the cause is "proposed by a fresh agent, because an agent grading its
own work skews positive".[^rounds-design] The author's document-review tool has a related rule: "The reviewer
gets the original request with the document; the writer's 'done' is never the verdict." (from its notes on the
papers).[^cause-rule]

## Related

Each line below is our own summary of that note.

- **[Fresh reviewers](fresh-reviewers.md):** the same rule for the first review: no chat history, only the card.
- **[Is it fixed?](is-it-fixed.md):** the fresh check that each repair gets.
- **[A failed repair goes to the cause](failed-repair-to-cause.md):** when fresh checks keep saying "still failing", a
  fresh cause finder looks for the wrong assumption.

[^research-exam]: Author's research notes on reviewing agent work, [Marking an exam](../references/study-notes/reviewing-agent-work-research.md#marking-an-exam)
[^huang]: Huang et al. 2023, LLMs Cannot Self-Correct Reasoning Yet, [excerpt](../references/reviewing-work/huang-2023-self-correct.md)
[^tsui]: Tsui 2025, Self-Correction Bench, [excerpt](../references/reviewing-work/tsui-2025-self-correction-blind-spot.md)
[^song]: Song 2026, Cross-Context Review, [excerpt](../references/reviewing-work/song-2026-cross-context-review.md)
[^olausson]: Olausson et al. 2024, Is Self-Repair a Silver Bullet, [excerpt](../references/reviewing-work/olausson-2024-self-repair.md)
[^research-plugin]: Author's research notes on reviewing agent work, [What it means for a review plugin](../references/study-notes/reviewing-agent-work-research.md#what-it-means-for-a-review-plugin)
[^rounds-design]: Author's design notes for the review plugin, [The loop as designed in round 3](../references/study-notes/review-plugin-rounds.md#the-loop-as-designed-in-round-3)
[^harness]: Harness design for long-running application development (Anthropic), [excerpt](../references/reviewing-work/anthropic-harness-design.md)
[^rounds-show]: Author's design notes for the review plugin, [What the numbers show](../references/study-notes/review-plugin-rounds.md#what-the-numbers-show)
[^research-judges]: Author's research notes on reviewing agent work, [Reviewers and judges](../references/study-notes/reviewing-agent-work-research.md#reviewers-and-judges)
[^cause-rule]: Author's design notes for the review plugin, [The cause rule in the document-review tool](../references/study-notes/review-plugin-rounds.md#the-cause-rule-in-the-document-review-tool)
