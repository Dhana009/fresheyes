---
type: Reference
title: "Study notes: the review-plugin design and its three review rounds"
description: "Use when checking what the reviewing-work ideas cite about the author's own review loop. A cleaned excerpt: the three review rounds of the review-plugin design in numbers, what the numbers show, the causes found after round 2, the loop as designed in round 3, the author's decisions on the review loop, and the cause rule of the author's document-review tool."
tags: [study-notes, reviewing-work, review-loop, case]
generated: { by: "claude-code/claude-opus-5-5", at: "2026-12-02T18:00:00Z" }
sources:
  - id: private-notes
    resource: the author's own design notes, review reports and decisions for the review plugin, 2026-11-30 to 2026-12-02 (not published; this file is the excerpt)
    title: Author's design notes for the review plugin
---

# Study notes: the review-plugin design and its three review rounds

The author is designing a review plugin built on Google's Elephant-Goldfish Model: one writing session (the elephant)
and fresh reviewers with no chat history (the goldfish), each with one perspective. A writing agent drafted the design;
five fresh reviewers reviewed it three times; the author asked for research when the rounds did not end. Only the lines
the reviewing-work ideas use are published here, cleaned of paths and names. "The writing agent" is the agent session
that wrote the design; "the author" is the person who asked for the plugin.

## The three rounds in numbers

Five fresh reviewers, three rounds, on the design document. Between rounds the writing agent rewrote the whole
document.

| | Round 1 | Round 2 | Round 3 |
|---|---|---|---|
| Design length | 235 lines | 411 lines (+75%) | 441 lines (+7%) |
| Raw findings (before merging duplicates) | about 95 | about 70 | about 55 |
| Earlier findings resolved | – | 16 of 29 (55%) | 10 of 36 (28%) |
| Earlier findings still open | – | 13 (12 of them "partly") | 26 |
| New findings (Blocker / Major / Nit) | 29 (8 / 14 / 7) | 23 (2 / 12 / 9) | 25 (2 / 14 / 9) |
| What the reviewers were given | design, asks, research, 2 rule files | + the round-1 report | + the causes, the round-1 and round-2 reports |

## What the numbers show

- "Raw findings fell (95 → 70 → 55) and Blockers fell (8 → 2 → 2), but new deduplicated findings did not
  (29 → 23 → 25). The loop was converging on the most serious problems and not on the total count."
- "The document grew by 75% in one rewrite. Every new line is new ground to review."
- "Answering a finding often meant adding a table, a state machine or a threat model, each of which the next round
  reviewed for the first time."
- "In round 3, 0 of the 4 written causes were fully removed."
- "Nobody can now say how many round-3 findings sit on rewritten text and how many on text that never changed. The
  round-1 version was overwritten, so there is no diff."
- "each round started five fresh reviewers. If one round of five catches part of the problems, the next five catch a
  partly different part, and the 'new' findings are partly old ones not caught before."
- "each round's reviewers were handed more material (round 3 read the two earlier reports and the causes) and judged
  against the five standards plus everything raised before" (a reading, not a measurement).
- "This is why 'resume the existing session and ask it to fix' did not work. The resumed session reads the work as its
  own (blind spot, self-attribution bias), has no outside check, and its explanation of what went wrong is the weak
  link." (No record of that attempt was found; the explanation comes from the literature.)

## The causes after round 2

Written after round 2: 13 of 29 round-1 findings were still open. "By the design's own rule, no round 3 until the cause
is written. Proposed by a fresh cause finder (read-only agent, given both reports, the design, the asks and [the
document-review tool's] code); accepted by the author (Claude)", that is, by the writing agent. The design's next
version says it "is rewritten from those four".

- The habit behind all four: "each finding was answered with a sentence at the spot it named, so the named part was
  fixed and the part next to it was not (12 of the 13 are 'partly')."
- R1, wrong assumption: "writing a lock down means it holds against the author's session". Check: "a threat table
  (actor, channel, lock, test)". Ask the person: "must the author's session be unable to weaken its review by any
  means, or only by accident?" Accepted.
- R2, wrong assumption: "naming [a module] carries its behaviour"; "the design wrote a different command line from
  memory." Check: "compare each claim with [the tool's] source; copy exact flags and keys into the design." Accepted.
- R3, wrong assumption: "describing a format, state or setting is the same as giving it." Check: "every name in
  backticks appears in a table or a literal example". Accepted.
- R4, wrong assumption: "an item id failing twice is a repeat by the author. It can also be a reviewer's own earlier
  miss, an absence that cannot be quoted, or an untrusted reviewer." Ask the person: "when is it 'the same wall', and
  what happens when no reviewer can be trusted yet?" "Accepted; [the person's] answer decides the counting rule".
- "Lesson for the plugin itself: The round-1 version of the design was overwritten, so the cause finder had no diff:
  the snapshot per round (round-N/) is needed".

## The loop as designed in round 3

- "Lock and snapshot. The controller … copies the work and each file it links to into round-N/."
- Who does what: the reviewer runs as a "claude -p child per perspective", the repair checker as a "claude -p child per
  finding marked 'fix'", and the cause finder as a "claude -p child" (each a separate, new process with no chat
  history); the elephant is "the author's session"; the person decides contests in the chat.
- Reviewers each run in "a fresh empty folder outside the project", with read-only tools and a card. A reviewer
  "Writes: nothing; answers on stdout as JSON", and "answers go to the controller's stdout only".
- "Check. Code validates each answer against the schema, each finding's item id against the checklist, and each quote
  against the snapshot (within three lines); an absence finding names what is missing and where it should be, and code
  checks the named words are indeed not in the work."
- "Merge. Code removes duplicates … sorts by severity … marks a finding pre-existing when its quote was already in the
  cycle's first snapshot (so the author is not blamed for what was there before)".
- "Repair check (from round 2). For each finding the elephant marked 'fix', a repair checker gets only that finding and
  the old and new text of its place, and answers fixed or still failing. This is separate from the fresh review, so
  reviewers never see their own earlier findings and are not anchored by them."
- "A failed repair is a finding the elephant marked 'fix' whose repair check says still failing, or whose item fails
  again in the fresh review at the same place." "When one item reaches repeat_limit failed repairs (default 2), the
  target moves to waiting_for_cause for that item".
- "Failures are counted per (target, item id) within the cycle. A new finding on an item the author never tried to fix
  is not a failed repair, even if the reviewer missed it before; it is an ordinary finding."
- The cause finder is "Started when an item reaches the repeat limit, with: the item's checklist text, each failed
  repair (finding, the fix, the repair check), the diffs between those rounds' snapshots, the work's assumptions … It
  answers which assumption makes the repair fail, the evidence, and whether it can be checked in the project or must be
  asked."
- "the cause is proposed by a fresh agent, because an agent grading its own work skews positive and 57.9% of decisive
  errors are wrong beliefs the author already holds".
- In the state table: "any | a contest is marked | waiting_for_person for that finding".
- "elephant: marks each finding fix / contest"; "contest ──▶ the person decides (typed by the person)"; "rulings are
  accepted only from the UserPromptSubmit hook, which sees what the person typed".
- "A pre-existing finding and a contest the person upholds never count."
- The card: "For each perspective chosen by size, code writes the card … The work is the only author text on it; the
  request comes from captured sources".
- Tests planned: "a finding with a wrong item id or a missing quote is dropped; an absence finding naming present words
  is dropped".
- "the person rules: uphold, overrule, answer, close, raise the cap by one, or reset with a reason".
- Left for later: "A refuter for contests and reviewers from another model family, when a real case shows the need."
- "the round number reaches round_cap" → "waiting_for_person ('step back and reconsider the approach')".
- The knowledge pages it plans: "rebuttal-pressure: contests go to the person, never back to the reviewer"; "fresh-reviewer:
  reviewers start with no chat history and see only their card"; "evidence-before-verdict: every finding carries a
  quote or a named absence; code checks it".

## The author's decisions

| Date | Decision | The author's words |
|---|---|---|
| 2026-12-02 | Launch reviewers when the work is done and there is enough signal; how many depends on the amount of work | "you don't need to launch hundreds of people for every single change. You launch them at a given moment once the work is done… launching them should give you some value"; "depends on the amount of work you are doing" |
| 2026-12-02 | The review loop: set the pass bar, find once widely (3 fresh runs per perspective, one frozen list), then after fixes ask only "is it fixed?" and "did the fix break anything?"; late finds noted; a fix failing twice goes to the cause finder; 3 rounds, then the author | "got it clear"; "clear" |
| 2026-12-02 | All of this lives in the plugin's knowledge with its sources | "All this information has to be there in the plugin… and we should have the source info from where we got all this" |
| 2026-12-02 | The plugin carries its knowledge inside it, and every rule rests on it | "in the review agent, this all knowledge has to be there, okay? It's not just randomly you write something" |

## The cause rule in the document-review tool

The author's document-review tool (truescribe), decision 0009, accepted 2026-11-30: "When the same review point fails
again, stop rewriting and find the wrong assumption."

- The author, 2026-11-30: "it's not about just hitting the wall hard… you tried it once, it's getting the same problem.
  So now you stop and understand what's happening. You come back to the cause."
- Chosen option: "Count failures per review point; on the second failure of the same point, require a cause entry
  (assumptions listed, each checked or asked) before the next rewrite is reviewed".
- "Good, because code checks the cause entry exists"; "Bad, because the writer may list weak assumptions; the reviewer
  judges the rewrite as usual".
- Against "Keep rewriting until it passes": "repairing the wrong cause is 39% of wasted execution (Zhao et al. 2026)".
- Against handing over with nothing else: "it hands over the symptom without the cause; the person starts from
  nothing".
- The tool's notes on the three papers behind the rule (Zhao; Edwards and Schuster; Gulati): "All three study coding
  agents; applying them to documents is our inference."
- The tool's notes on the papers: "The reviewer gets the original request with the document; the writer's 'done' is
  never the verdict."
- The same notes: "A review failure is a symptom; the cause is usually an earlier wrong assumption or a
  missed piece of information." "When the same point fails again, stop rewriting: list the assumptions behind it, check
  each against the request or the source, or ask the person, then rewrite from the corrected one."

## Why the author asked for the research

- "Each round fixes some and adds some more. That is the actual problem… because all these are models… that's what we
  have to research"
- "understand how important it is to review the work. This is very important"
