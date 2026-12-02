---
type: Idea
title: "Evidence before verdict"
description: "Use when deciding whether a reviewer's finding is real before anyone acts on it. Every finding carries evidence that code can check (a quote, a line, a named absence, or a test that runs), judged against a fixed checklist; a finding without it is dropped, because reviewers can agree, even unanimously, on a flaw that does not exist."
tags: [reviewing-work, evidence, verification, false-positive, checklist, llm-judge, grounding, hallucination]
x-unfold-questions:
  - "What must a review finding carry before the writer acts on it?"
  - "My reviewer agents report hallucinated findings; how do I check each quote before acting on it?"
  - "Ten reviewers all agreed on a bug that was not there; how could that happen?"
  - "Should I trust a finding because several reviewers agree on it?"
  - "What is grounding a finding, or a run-it check before a verdict?"
  - "What is the difference between a checklist judge and a judge that gives one overall score?"
  - "How can code check that a reviewer's quote is really in the work?"
  - "How do I handle a finding that says something is missing, which cannot be quoted?"
  - "Do checklists make an AI judge agree with people more often?"
generated: { by: "claude-code/claude-opus-5-5", at: "2026-12-02T18:00:00Z" }
sources:
  - id: refute
    resource: ../references/reviewing-work/agarwal-2026-refute-or-promote.md
    title: "Refute-or-Promote (Abhinav Agarwal, arXiv 2604.19049), abstract, as kept in the bank's excerpt. CC BY 4.0"
  - id: kim-correlated
    resource: ../references/reviewing-work/kim-2025-correlated-errors.md
    title: "Correlated Errors in Large Language Models (Kim, Garg, Peng, Garg, arXiv 2506.07962), as kept in the bank's excerpt"
  - id: research-judges
    resource: ../references/study-notes/reviewing-agent-work-research.md
    title: "Author's research notes on reviewing agent work: the section Reviewers and judges (secondhand claims marked)"
  - id: mast
    resource: ../references/reviewing-work/cemri-2025-mast.md
    title: "Why Do Multi-Agent LLM Systems Fail? (MAST, Cemri et al., arXiv 2503.13657), as kept in the bank's excerpt"
  - id: rounds-design
    resource: ../references/study-notes/review-plugin-rounds.md
    title: "Author's design notes for the review plugin: the section The loop as designed in round 3"
  - id: tick
    resource: ../references/reviewing-work/cook-2024-tick.md
    title: "TICKing All the Boxes: Generated Checklists Improve LLM Evaluation and Generation (Cook et al., arXiv 2410.03608), as kept in the bank's excerpt. CC BY 4.0"
  - id: kim-khashabi
    resource: ../references/reviewing-work/kim-khashabi-2025-rebuttal.md
    title: "Challenging the Evaluator: LLM Sycophancy Under User Rebuttal (Kim and Khashabi, arXiv 2509.16533), abstract, as kept in the bank's excerpt. CC BY 4.0"
  - id: rounds-causes
    resource: ../references/study-notes/review-plugin-rounds.md
    title: "Author's design notes for the review plugin: the section The causes after round 2"
---

**Everyday example** (our own): a referee's video review. A goal is disallowed because the replay shows the foul,
not because ten players shout that there was one.

## Problem

Reviewers can be confidently and jointly wrong.

- **Agreement is not proof.** "ten dedicated reviewers unanimously endorsed a non-existent Bleichenbacher padding oracle
  in OpenSSL's CMS module"; "it was killed only by a single empirical test".[^refute] Different models are wrong
  together: pairs "agree on average about 60% of the time when both models are incorrect", where chance gives
  1/3.[^kim-correlated] "Judges agreeing with each other is not proof they are right."[^research-judges]
- **Verifiers check the surface.** "many existing verifiers perform only superficial checks, despite being prompted to
  perform thorough verification, such as checking if the code compiles or if there are leftover TODO comments." In MAST,
  incorrect verification is 9.10% of failures and no or incomplete verification 8.20%.[^mast]
- **Invented and nitpick findings.** Generative reviewers produce "irrelevant or overly strict comments, such as nitpicks
  and hallucinations" (secondhand).[^research-judges]

## Solution

1. **Every finding carries evidence.** A quote of the work, a line, a test, or, for something missing, a named absence:
   "every finding carries a quote or a named absence; code checks it".[^rounds-design]
2. **Code checks the evidence before anyone reads the finding.** In the author's design, code checks "each quote against
   the snapshot (within three lines)"; for an absence finding it "checks the named words are indeed not in the
   work".[^rounds-design]
3. **Judge against a fixed checklist.** Each finding names a checklist item; code checks "each finding's item id against
   the checklist".[^rounds-design] Checklists of yes/no questions, each checking one requirement, raised exact agreement
   between an AI judge and people from 46.4% to 52.2%.[^tick]
4. **Drop what fails.** "a finding with a wrong item id or a missing quote is dropped; an absence finding naming present
   words is dropped".[^rounds-design]
5. **Where a claim can be run, run it.** After the phantom flaw, Refute-or-Promote made empirical verification
   mandatory; its gates dropped about 79% of 171 candidates before disclosure (83% of a 30-candidate subset, judged
   prospectively).[^refute] The same rule lets a late Blocker block (see [Late finds are noted](late-finds-noted.md)).

## Why it works

A check that runs is outside the reviewers' shared blind spots: the phantom flaw survived ten reviewers and fell to one
test.[^refute] MAST's lesson for verification: "More rigorous verification is needed", against real behaviour, as in the
chess program that "passes superficial checks (e.g., code compilation) but contains runtime bugs".[^mast] A checklist
turns a vague verdict into small questions that can be answered and compared.[^tick] Plain yes/no answers instead of
three-level grades raised human-judge agreement by about 20 points in another study (secondhand).[^research-judges]

## Other options and limits

- **Trust agreement between reviewers.** Correlated errors make agreement weak evidence.[^kim-correlated]
- **Let a long argument decide.** Detailed reasoning persuades a model even when its conclusion is wrong; see
  [Contests go to the person](contests-go-to-the-person.md).[^kim-khashabi]
- **Limits of this idea:** a quote proves where a finding points, not that it is right; some real problems are absences
  that cannot be quoted, which is why the absence finding exists.[^rounds-causes] Refute-or-Promote is a single-author,
  self-reported preprint, read from its abstract.[^refute]

## In practice

Refute-or-Promote ran a 31-day campaign across seven targets with gated reviewers who try to disprove each finding.
Ten reviewers unanimously endorsed a padding oracle in OpenSSL's CMS module that did not exist; a single empirical test
killed it, and the method made empirical verification mandatory. Its author notes that "No vulnerability was discovered
autonomously."[^refute] The author's review-plugin design takes the same line: every finding carries a quote or a named
absence, and code checks it before the merge.[^rounds-design]

## Related

Each line below is our own summary of that note.

- **[Fresh reviewers](fresh-reviewers.md):** who produces the findings this idea checks.
- **[Is it fixed?](is-it-fixed.md):** the repair check's answer also carries the changed lines as evidence.
- **[Late finds are noted](late-finds-noted.md):** a late Blocker may block only with a check that runs.
- **A good test (a page in another topic of the knowledge bank, not shipped):** what makes the test that settles a finding worth trusting.

[^refute]: Agarwal 2026, Refute-or-Promote, [excerpt](../references/reviewing-work/agarwal-2026-refute-or-promote.md)
[^kim-correlated]: Kim et al. 2025, Correlated Errors in Large Language Models, [excerpt](../references/reviewing-work/kim-2025-correlated-errors.md)
[^research-judges]: Author's research notes on reviewing agent work, [Reviewers and judges](../references/study-notes/reviewing-agent-work-research.md#reviewers-and-judges)
[^mast]: Cemri et al. 2025, MAST, [excerpt](../references/reviewing-work/cemri-2025-mast.md)
[^rounds-design]: Author's design notes for the review plugin, [The loop as designed in round 3](../references/study-notes/review-plugin-rounds.md#the-loop-as-designed-in-round-3)
[^tick]: Cook et al. 2024, TICK, [excerpt](../references/reviewing-work/cook-2024-tick.md)
[^kim-khashabi]: Kim and Khashabi 2025, Challenging the Evaluator, [excerpt](../references/reviewing-work/kim-khashabi-2025-rebuttal.md)
[^rounds-causes]: Author's design notes for the review plugin, [The causes after round 2](../references/study-notes/review-plugin-rounds.md#the-causes-after-round-2)
