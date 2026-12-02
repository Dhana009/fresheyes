---
type: Idea
title: "A failed repair goes to the cause"
description: "Use when the same review finding fails again after a fix. A repeat is a failed repair, not a new finding; after two failed repairs of one item, stop fixing and have a fresh cause finder name the wrong assumption behind it, check it or ask the person, and only then fix again, because repairing the wrong cause is the costliest way agents fail."
tags: [reviewing-work, root-cause, failed-repair, repeat-limit, wrong-assumption, false-premise, review-loop, cause-finder]
x-unfold-questions:
  - "What should happen when the same review finding fails again after a fix?"
  - "My agent keeps patching the same finding and it still fails; how do I find the wrong assumption behind it?"
  - "We keep hitting the same wall in every review round; how do we stop?"
  - "After how many failed fixes should an agent stop and rethink?"
  - "What is a root-cause step, a cause finder, or a wrong assumption check?"
  - "What is the difference between fixing the spot a reviewer named and fixing the assumption behind it?"
  - "Why do coding agents waste so many steps repairing the wrong problem?"
  - "Who should look for the cause: the agent that wrote the work or a fresh one?"
  - "What goes into a cause entry before the next rewrite is reviewed?"
  - "How long does a successful recovery usually take compared with a failed one?"
generated: { by: "claude-code/claude-opus-5-5", at: "2026-12-02T18:00:00Z" }
sources:
  - id: zhao
    resource: ../references/reviewing-work/zhao-2026-failure-as-a-process.md
    title: "Failure as a Process: An Anatomy of CLI Coding Agent Trajectories (Zhao et al., arXiv 2607.09510), findings 5 to 10, as kept in the bank's excerpt. CC BY 4.0"
  - id: rounds-causes
    resource: ../references/study-notes/review-plugin-rounds.md
    title: "Author's design notes for the review plugin: the section The causes after round 2"
  - id: rounds-design
    resource: ../references/study-notes/review-plugin-rounds.md
    title: "Author's design notes for the review plugin: the section The loop as designed in round 3"
  - id: cause-rule
    resource: ../references/study-notes/review-plugin-rounds.md
    title: "Author's design notes for the review plugin: the section The cause rule in the document-review tool (its decision 0009)"
  - id: research-plugin
    resource: ../references/study-notes/reviewing-agent-work-research.md
    title: "Author's research notes on reviewing agent work: the section What it means for a review plugin"
  - id: rounds-show
    resource: ../references/study-notes/review-plugin-rounds.md
    title: "Author's design notes for the review plugin: the section What the numbers show"
---

**Everyday example** (our own): a car that keeps pulling to one side. After the second wheel alignment that does not
help, a good mechanic stops aligning and asks what else could cause it, such as a worn tyre or a bent part, instead of
aligning a third time.

## Problem

When a fix fails, the easy move is another fix. But repeated repairs usually aim at the wrong cause.

- **Repairing the wrong cause is the costliest failure.** In 1,184 failed runs of coding agents: "Repeatedly fixing the
  wrong cause accounts for 39% of all wasted execution, making it the most costly failed recovery behavior". It occurs
  in only 24% of failed runs but takes 39% of the wasted steps. "Rather than reconsidering its diagnosis, the agent
  repeatedly applies repairs that are individually plausible but target the wrong underlying cause."[^zhao]
- **Most decisive errors are wrong beliefs, not lack of skill.** "Most decisive errors are epistemic (57.9%) rather than
  competence-related (32.8%)": the information "is already available but is ignored, forgotten, or misinterpreted".
  "False premises are the single largest trigger of decisive errors (30.7%)", and once one is adopted, "subsequent
  reasoning remains internally consistent but is built on an incorrect foundation".[^zhao]
- **Failed recoveries keep going.** "Only 18% of failed recoveries terminate immediately; the remaining 82% continue
  executing without actual progress."[^zhao]

In the author's own loop, the repeats came from a habit: "each finding was answered with a sentence at the spot it
named, so the named part was fixed and the part next to it was not (12 of the 13 are 'partly')."[^rounds-causes]

## Solution

1. **Count failed repairs, not findings.** A failed repair is "a finding the elephant marked 'fix' whose repair check
   says still failing, or whose item fails again in the fresh review at the same place." Failures are counted per item
   within the cycle.[^rounds-design]
2. **Stop at two.** "When one item reaches repeat_limit failed repairs (default 2), the target moves to waiting_for_cause
   for that item".[^rounds-design] The author's document-review tool has the same rule: "on the second failure of the
   same point, require a cause entry (assumptions listed, each checked or asked) before the next rewrite is
   reviewed".[^cause-rule]
3. **A fresh cause finder names the wrong assumption.** It gets the item, the failed repairs, the diffs between rounds
   and the work's assumptions, and answers which assumption makes the repair fail. The cause is "proposed by a fresh
   agent, because an agent grading its own work skews positive and 57.9% of decisive errors are wrong beliefs the author
   already holds".[^rounds-design]
4. **Check the assumption, or ask the person.** "When the same point fails again, stop rewriting: list the assumptions
   behind it, check each against the request or the source, or ask the person, then rewrite from the corrected
   one."[^cause-rule]
5. **Only then fix again,** from the corrected assumption. Code checks that the cause entry exists before the next
   round.[^cause-rule]

**Worksheet: one cause entry.** The causes the author's cause finder wrote after round 2 used this shape; the example row
is the fourth.[^rounds-causes]

| Item that failed again | The wrong assumption | How to check it, or what to ask the person |
|---|---|---|
| (example) the repeat rule | "an item id failing twice is a repeat by the author" | it can also be "a reviewer's own earlier miss, an absence that cannot be quoted, or an untrusted reviewer"; ask the person: "when is it 'the same wall'?" |

## Why it works

Good recoveries are short: "Successful recoveries are much shorter than failed ones (median 5 vs. 12 execution steps)",
and "Once a recovery attempt continues substantially longer than typical successful recovery, the agent should
reconsider its diagnosis rather than continue to repair."[^zhao] The paper's advice for agents: "Future coding agents
should prioritize validating the diagnosed cause before continuing to repair it", and "explicitly validate critical
assumptions".[^zhao] The author's rule in their own words: "you tried it once, it's getting the same problem. So now you
stop and understand what's happening. You come back to the cause."[^cause-rule]

## Other options and limits

- **Keep rewriting until it passes.** "repairing the wrong cause is 39% of wasted execution (Zhao et al.
  2026)".[^cause-rule]
- **Hand it to the person after a fixed number of failures, with nothing else.** "it hands over the symptom without the
  cause; the person starts from nothing".[^cause-rule]
- **Limits of this idea:** the three papers behind it study coding agents; applying them to documents is the author's
  inference.[^cause-rule] The writer may list weak assumptions.[^cause-rule] "Finding the cause costs a step"; "a wrong cause leads to a wrong
  broad fix".[^research-plugin]
  Fixing the cause can still leave the round cap to end the loop (see [Round cap, then step back](round-cap-step-back.md)).

## In practice

After round 2 of the author's review-plugin design, 13 of 29 round-1 findings were still open. "By the design's own
rule, no round 3 until the cause is written." A fresh, read-only cause finder named four wrong assumptions (R1 to R4),
and the writing agent accepted them; the next version was "rewritten from those four".[^rounds-causes] In round 3, "0
of the 4 written causes were fully removed."[^rounds-show] The full story is in
[Three review rounds of the review-plugin design](three-review-rounds.md).

## Related

Each line below is our own summary of that note.

- **[Is it fixed?](is-it-fixed.md):** the check whose "still failing" counts as a failed repair.
- **[Repair in a fresh session](repair-in-a-fresh-session.md):** why the cause finder is a fresh agent, not the writer.
- **[Round cap, then step back](round-cap-step-back.md):** the limit on the whole loop, beside this limit on one item.
- **Clear failures (a page in another topic of the knowledge bank, not shipped):** a failure must say what broke and where; a cause entry adds
  why.

[^zhao]: Zhao et al. 2026, Failure as a Process, findings 5 to 10, [excerpt](../references/reviewing-work/zhao-2026-failure-as-a-process.md)
[^rounds-causes]: Author's design notes for the review plugin, [The causes after round 2](../references/study-notes/review-plugin-rounds.md#the-causes-after-round-2)
[^rounds-design]: Author's design notes for the review plugin, [The loop as designed in round 3](../references/study-notes/review-plugin-rounds.md#the-loop-as-designed-in-round-3)
[^cause-rule]: Author's design notes for the review plugin, [The cause rule in the document-review tool](../references/study-notes/review-plugin-rounds.md#the-cause-rule-in-the-document-review-tool)
[^research-plugin]: Author's research notes on reviewing agent work, [What it means for a review plugin](../references/study-notes/reviewing-agent-work-research.md#what-it-means-for-a-review-plugin)
[^rounds-show]: Author's design notes for the review plugin, [What the numbers show](../references/study-notes/review-plugin-rounds.md#what-the-numbers-show)
