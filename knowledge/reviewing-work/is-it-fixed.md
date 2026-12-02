---
type: Idea
title: "Is it fixed?"
description: "Use when the writer has fixed the findings of a review and the work goes back for checking. For each finding marked fixed, a fresh check sees only that finding and the text of its place before and after, and answers fixed or not fixed with the changed lines as evidence; it never re-reviews the whole work."
tags: [reviewing-work, repair-check, re-review, verification, review-loop, resolved, follow-up-review]
x-unfold-questions:
  - "How do I check whether the findings from the last review were really fixed?"
  - "After the second review round, half the old findings were only partly fixed and the reviewers found new ones; what went wrong?"
  - "Should the same reviewers look at the revised work, or a new checker per finding?"
  - "What is a repair check, or a resolved-or-not check on a frozen finding?"
  - "What is the difference between re-reviewing the whole document and checking each repair?"
  - "What should a repair checker be given: the whole work or only the old and new text?"
  - "Why does a journal editor judge the revision himself instead of sending it back to the reviewers?"
  - "What counts as evidence that a finding was resolved?"
  - "What happens when a repair checker says a finding is still failing?"
generated: { by: "claude-code/claude-opus-5-5", at: "2026-12-02T18:00:00Z" }
sources:
  - id: heard
    resource: ../references/reviewing-work/heard-2022-second-round.md
    title: "Let's stop (usually) with the second round of review (Stephen Heard, 2022), as kept in the bank's excerpt. Short quotes with credit"
  - id: rounds-design
    resource: ../references/study-notes/review-plugin-rounds.md
    title: "Author's design notes for the review plugin: the section The loop as designed in round 3"
  - id: rounds-causes
    resource: ../references/study-notes/review-plugin-rounds.md
    title: "Author's design notes for the review plugin: the section The causes after round 2"
  - id: rounds-numbers
    resource: ../references/study-notes/review-plugin-rounds.md
    title: "Author's design notes for the review plugin: the section The three rounds in numbers"
  - id: anthropic-review
    resource: ../references/reviewing-work/anthropic-code-review.md
    title: "How the Claude Code team does code review (Anthropic, claude.dev), as kept in the bank's excerpt. Anthropic, all rights reserved; short quotes; vendor"
  - id: research-plugin
    resource: ../references/study-notes/reviewing-agent-work-research.md
    title: "Author's research notes on reviewing agent work: the section What it means for a review plugin"
  - id: decisions
    resource: ../references/study-notes/review-plugin-rounds.md
    title: "Author's design notes for the review plugin: the section The author's decisions"
  - id: song
    resource: ../references/reviewing-work/song-2026-cross-context-review.md
    title: "Cross-Context Review (Tae-Eun Song, arXiv 2603.12123), abstract, as kept in the bank's excerpt. CC BY 4.0"
  - id: harness
    resource: ../references/reviewing-work/anthropic-harness-design.md
    title: "Harness design for long-running application development (Anthropic Engineering), as kept in the bank's excerpt. Anthropic, all rights reserved; short quotes; vendor"
  - id: huang
    resource: ../references/reviewing-work/huang-2023-self-correct.md
    title: "Large Language Models Cannot Self-Correct Reasoning Yet (Huang et al., arXiv 2310.01798), as kept in the bank's excerpt"
---

**Everyday example:** a journal editor reading a revised paper. He judges whether the authors answered each
reviewer comment, instead of sending the paper out to be reviewed again: "I should be able to judge whether the authors
have responded appropriately."[^heard]

## Problem

Sending fixed work back for a full review turns a check into a new discovery round. A journal editor on sending a
revision back: re-using the first reviewers, who had "already had their say", meant "implicitly asking them to find new
issues to comment on"; using new reviewers meant "I moved the goalposts."[^heard] Reviewers who see their own earlier
findings are also anchored by them.[^rounds-design]

Fixes are often partial. In the author's review loop, "each finding was answered with a sentence at the spot it named,
so the named part was fixed and the part next to it was not (12 of the 13 are 'partly')."[^rounds-causes] Round 2
resolved 16 of 29 earlier findings (55%); round 3 resolved 10 of 36 (28%).[^rounds-numbers] Anthropic's reviewer rule
exists for the same reason: "Flag the class of bug, so the author fixes every instance, not one line."[^anthropic-review]

## Solution

After the writer fixes, check each repair on its own, with a narrow question.

1. **Only findings marked "fix" are checked.** The writer marks each finding fix or contest; contests go to the person
   (see [Contests go to the person](contests-go-to-the-person.md)).[^rounds-design]
2. **One fresh check per finding.** A repair checker (a fresh agent with no chat history) "gets only that finding and the
   old and new text of its place, and answers fixed or still failing."[^rounds-design]
3. **The answer carries evidence.** "Each later round answers one question per frozen finding: resolved or not, with the
   changed lines quoted."[^research-plugin]
4. **Keep it apart from any new review.** "This is separate from the fresh review, so reviewers never see their own
   earlier findings and are not anchored by them."[^rounds-design]
5. **A "still failing" is a failed repair.** It is counted per item; at two failed repairs of one item the loop stops
   and looks for the cause (see [A failed repair goes to the cause](failed-repair-to-cause.md)).[^rounds-design]

The author decided this question order on 2026-12-02: after fixes, ask only "is it fixed?" and "did the fix break
anything?".[^decisions]

## Why it works

A narrow question gets a narrow answer. The editor judges the response to each comment himself, and would send a paper
out again only when he "genuinely can't judge whether the new version satisfies the suggestions"; he puts the cases he
can judge at at least 90%.[^heard] Anthropic's re-review changes (a round cap, "Diff-only re-review after the first few
passes", "No repeats of findings already posted") cut pull requests needing five or more rounds from 8.9% to 1.5%; the
post does not split which change did which.[^anthropic-review]

A checker in a fresh session also sees more than the writer would: a second review scored F1 28.6% in a fresh session
against 21.7% in the same session.[^song] The details are in [Repair in a fresh session](repair-in-a-fresh-session.md).

## Other options and limits

- **Send the whole work back to the same reviewers.** They find new issues instead of judging the old
  ones.[^heard]
- **Ask the writer whether it is fixed.** "agents reliably skew positive when grading their own work."[^harness]
- **Limits of this idea:** the checker sees only the place of its finding, so a fix that breaks something elsewhere is
  not its job; that is [Did the fix break anything?](did-the-fix-break-anything.md). A fix at the named spot can still
  miss the same problem next to it (12 of 13 repeats were "partly" fixed), so the finding should name the class of
  problem, not one line.[^rounds-causes] [^anthropic-review]
- **"Fixed" is a model's judgement.** Where a test or another outside check exists, it is the better evidence:
  improvements from self-correction "vanish when oracle labels are not available".[^huang]

## In practice

In the author's review-plugin design, rounds 2 and 3 sent the whole rewritten document to five fresh reviewers with the
earlier reports. Only 55% and then 28% of earlier findings were resolved, and 12 of the 13 repeats after round 2 were
"partly" fixed.[^rounds-numbers] [^rounds-causes] The design's next version added the repair check: one checker per
finding marked "fix", given only that finding and the old and new text of its place.[^rounds-design] The full story is
in [Three review rounds of the review-plugin design](three-review-rounds.md).

## Related

Each line below is our own summary of that note.

- **[Find once, widely](find-once-widely.md):** makes the frozen list that this check walks, one finding at a time.
- **[Did the fix break anything?](did-the-fix-break-anything.md):** the second question after a fix, on the changed text
  only.
- **[A failed repair goes to the cause](failed-repair-to-cause.md):** what happens when this check says "still failing"
  twice.
- **[Evidence before verdict](evidence-before-verdict.md):** every answer, "fixed" included, carries a quote code can
  check.

[^heard]: Heard 2022, Let's stop (usually) with the second round of review, [excerpt](../references/reviewing-work/heard-2022-second-round.md)
[^rounds-design]: Author's design notes for the review plugin, [The loop as designed in round 3](../references/study-notes/review-plugin-rounds.md#the-loop-as-designed-in-round-3)
[^rounds-causes]: Author's design notes for the review plugin, [The causes after round 2](../references/study-notes/review-plugin-rounds.md#the-causes-after-round-2)
[^rounds-numbers]: Author's design notes for the review plugin, [The three rounds in numbers](../references/study-notes/review-plugin-rounds.md#the-three-rounds-in-numbers)
[^anthropic-review]: How the Claude Code team does code review (Anthropic), [excerpt](../references/reviewing-work/anthropic-code-review.md)
[^research-plugin]: Author's research notes on reviewing agent work, [What it means for a review plugin](../references/study-notes/reviewing-agent-work-research.md#what-it-means-for-a-review-plugin)
[^decisions]: Author's design notes for the review plugin, [The author's decisions](../references/study-notes/review-plugin-rounds.md#the-authors-decisions)
[^song]: Song 2026, Cross-Context Review, [excerpt](../references/reviewing-work/song-2026-cross-context-review.md)
[^harness]: Harness design for long-running application development (Anthropic), [excerpt](../references/reviewing-work/anthropic-harness-design.md)
[^huang]: Huang et al. 2023, LLMs Cannot Self-Correct Reasoning Yet, [excerpt](../references/reviewing-work/huang-2023-self-correct.md)
