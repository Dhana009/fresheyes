---
type: Reference
title: "Study notes: reviewing agent work (research notes)"
description: "Use when checking what the reviewing-work ideas cite from the author's research notes on agents reviewing agents' work. A cleaned excerpt: pooled reviewer runs, late finds in standards bodies and journals, pass bars fixed before review, freezing the finding list, debate and repeated rounds, what it means for a review plugin, and the everyday picture of marking an exam; secondhand claims are marked."
tags: [study-notes, reviewing-work, review-loop, research-notes]
generated: { by: "claude-code/claude-opus-5-5", at: "2026-12-02T18:00:00Z" }
sources:
  - id: private-notes
    resource: the author's own research notes on reviewing agent work, 2026-12-02 (not published; this file is the excerpt)
    title: Author's research notes on reviewing agent work
---

# Study notes: reviewing agent work (research notes)

The author ran two small web checks on 2026-12-02: what goes wrong when AI agents review other agents' work, and why a
write, review, fix, review-again loop keeps finding new problems. Only the lines the reviewing-work ideas use are
published here, cleaned of paths and names. The marks are the notes' own: **(secondhand)** means the claim comes from a
search summary or someone else's write-up, not the source itself; **(vendor)** means a company reporting on its own
product. The first-hand sources have their own excerpts in the references folder.

## Pooled reviewer runs

- "Ten identical runs on one codebase gave 243 distinct locations, of which only 56 appeared in every run; 3 runs caught
  about three-quarters of the 10-run union and 5 runs about 86%" (secondhand: the abstract page did not show these
  numbers). The notes attribute this to arXiv 2609.05335; that paper's abstract page, opened again on 2026-12-02, is
  about a different subject (turning CVE patch history into detection rules), so these numbers are unconfirmed.
- "In a security benchmark, 80 of 161 unmatched finding signatures appeared in only 1 of 5 runs, while about 85% of real
  hits recurred in all five" (Snyk VulnBench JS, https://arxiv.org/pdf/2606.15762, secondhand).
- "Pooling all runs of one model gave 26.7% recall, above its best single run" (PROBE, https://arxiv.org/pdf/2610.35987,
  secondhand).
- Cost: "N times the tokens (multi-agent ≈ 15× chat, earlier report); a union also collects one-off false findings".
- From Anthropic's multi-agent research post (vendor): "multi-agent systems use about 15× more tokens than chats"
  (https://www.anthropic.com/engineering/multi-agent-research-system).

## Late finds in standards and journals

- "ISO FDIS: comments 'noted for future consideration'; 'Technical changes to an approved FDIS are not allowed'"
  (secondhand, ISO/IEC Directives Part 1 via a search summary).
- "The journal norm: no new major issues in later rounds except problems 'your changes created, or something serious
  they missed the first time'" (NIHR guide, https://www.dementiaresearcher.nihr.ac.uk/how-to-respond-to-reviewers/,
  secondhand).
- Risk: "A late real Blocker ships unless the exception is used; the exception needs a rule (evidence, not opinion)".

## A pass bar fixed before review

- "NASA: a review is complete when all review item discrepancies (RIDs) have an agreed disposition" (secondhand, NPR
  7123.1 via a search summary).
- Cost and risk: "Writing the bar costs time up front; a bar set too low passes weak work; one set too high never
  passes".
- "Who Drifted": "A stricter scoring prompt alone lowered scores by 0.04 to 0.23 points" (arXiv 2606.15474,
  secondhand).

## Freezing the finding list

- "Freeze the finding list after discovery; later rounds only check the repairs."
- Risk: "A real old problem missed in round 1 is not found by the loop. Needs a separate, non-blocking sweep (Anthropic
  runs nightly reviews over existing code)."
- "Review only the changed region for new problems" has the risk: "A fix can break text outside its diff (a reference
  elsewhere now wrong); needs a way to name what each change touches".
- "Voting and fresh sessions both cut noise and some real findings with it. No source gives the recall lost."

## Damage and cycles

- "Do not send correct parts back to be 'fixed'; detect cycles": "Damage to correct code up to 42.4% per pass; cycles
  'ad infinitum'; the study stopped a chain when a state repeated."
- Cost and risk: "Needs a snapshot per round to see a repeat; 'correct' must be decided by a check, not by the fixer".
- "What the evidence supports is keeping a snapshot and a diff, and reviewing only the diff, whatever the edit style."
- "The evidence on 'rewrite versus targeted edit' is mixed; what is not mixed is that new text needs reviewing and
  unchanged text should not need it again."

## Debate and repeated rounds

- "Most of the gain is in the first one to three rounds; on StrategyQA more debate rounds lowered accuracy"
  (arXiv 2502.19130); "disputed cases ending in a wrong consensus rose from 14.2% at round 1 to 23.9% at round 3"
  (arXiv 2604.07667) (all secondhand, search summary only).
- "Regenerating a whole output can add faults the original did not have": "regeneration may introduce new violations
  that were not present in the original output" (secondhand; a search summary named LaSEr-Edit, arXiv 2407.00740, not
  confirmed).
- "Targeted edits are not proven safer than rewrites. In code, whole-file edits damaged and cycled less than
  search/replace edits."

## What it means for a review plugin

1. "Split the loop into two kinds of round. Round 1 is discovery … Later rounds are repair checks, not new discovery."
2. "Freeze the finding list at the end of discovery. Each later round answers one question per frozen finding:
   resolved or not, with the changed lines quoted."
3. "Review only what changed for new problems, and only at Blocker or Major. New findings must cite changed lines;
   findings on unchanged text are 'late'."
4. "Late finds do not block, with one exit. Logged for later, unless a Blocker with a run-it check behind it."
5. "Write the pass bar before the first review, and keep it fixed for the cycle. Which severities block, what 'done'
   means; reviewers get the frozen bar, not a growing pile of past reports."
6. "Check repairs in fresh sessions; never resume the writer's session to review or self-fix."
7. "Keep a snapshot of every round and refuse whole rewrites inside a cycle. A rewrite starts a new cycle with a new
   discovery round, as a journal treats 'essentially a different manuscript'." The snapshot "also makes cycles visible … and lets
   the cause finder see a diff".
8. "Stop by rule: pass when every frozen Blocker and Major is resolved and the diff review finds no new Blocker or
   Major; otherwise stop at round 3 and ask the person to step back."
- On fixing the cause: "Fix the cause and the class, not the spot"; cost and risk: "Finding the cause costs a step (the
  plugin's cause finder); a wrong cause leads to a wrong broad fix".
9. "Optionally, estimate what is left from how much the reviewers overlap in discovery, as a warning sign only, since
   LLM reviewers are not independent."

## Stopping and the person

- Round cap, then step back: cost and risk: "Work can stop with known problems; the cap number is a guess, not
  derived".
- "A person decides when it is good enough": the editor ("I should be able to judge whether the authors have responded
  appropriately"), the IETF (consensus when "all issues are addressed, but not necessarily accommodated"), Google
  ("Don't let a CL sit around"). Cost and risk: "Takes the person's time; [the person] cannot judge technical detail
  ([the author's] rule), so the plugin must give [the person] a decision, not a list".

## Reviewers and judges

- "Nitpicks and invented findings": generative reviewers produce "irrelevant or overly strict comments, such as nitpicks
  and hallucinations" (arXiv 2505.17928, secondhand). "Most sampled functional false positives traced to the reviewer
  missing context" (SWR-Bench via a vendor guide, secondhand).
- "Leaking the writer's reasoning. No direct study. Indirect: a reviewer that reads the work inside the writer's turn
  misses more (Self-Attribution Bias), and detailed reasoning persuades even when wrong (Kim and Khashabi)."
- "For the plugin: when the writer contests a finding, a long argument can win even when it is wrong."
- "Judges agreeing with each other is not proof they are right."
- "Yes/no instead of 3-level grades: human-judge agreement up about 20 points" (ResearchRubrics, arXiv 2511.07685,
  secondhand).

## Marking an exam

The notes' everyday picture for reviewers: "marking an exam. A student who marks their own paper gives full marks. A
teacher with the answer key locked in a drawer does not, but leave the key on the desk and some students copy it."

## Open questions

- "Any study measuring LLM reviewers getting stricter round by round (severity drift): not found."
- "A controlled study of targeted edits versus full rewrites for documents in a review loop: not found; the code study
  points the other way."
- "Capture-recapture with LLM reviewers: not found; untested."
- "The recall lost by voting or by freezing the list: no source gives it."
