---
status: accepted
date: 2026-12-03
decision-makers: the owner
---

# Judge work against the person's own messages, not the author's summary

## Context and Problem Statement

A fresh reviewer judges the work against "what was asked" (their_words on its card). Up to v0.3 that came from
`--ask`, `--request` or the work's own "Request" section, and the agent being reviewed fills all three. In a trial on
2026-12-03 the analyst character's requirements list missed three needs the person gave in later answers; they were
missing from its Request section too, so the review had nothing to judge them against and passed the list. The owner:
"the person is already giving right". The first design said the same ("The work is the only author text on it; the
request comes from captured sources"); prompt capture had been cut in design review round 4 because it took "ok" and
"go" as the request and mixed in other sessions' prompts.

## Decision Drivers

* The one being reviewed must not set the yardstick it is judged by.
* One chat covers many topics ("your chats run long and cover many topics"): unrelated talk must not become a need.
* The round-4 breaks must stay fixed: no "ok"/"go", no other session's prompts.
* Every caller keeps giving what it gives today (`--work`, `--level`, `--why`, `--check`, `--fixer`, `--name`).

## Considered Options

* fresheyes reads the person's typed messages from the caller's own session, in a window anchored at the work's first
  touch, and every request finding must quote them (chosen)
* Every caller passes the person's words verbatim
* Keep `--ask` and the Request section, and only warn

## Decision Outcome

Chosen option: "fresheyes reads the person's typed messages…", because only it takes the yardstick out of the author's
hands while keeping the caller's other inputs. Details: `docs/design/v0.4/plan.md` and `spec.md` (Card).

### Consequences

* Good, because a need the author left out can now be found, and every such finding shows the person's own line.
* Good, because a plugin's prompt, Claude Code's own text, rulings and short replies never count as the request.
* Bad, because a need said more than `request_before` (12) messages before the work was first touched is missed, and a
  message about another topic inside the window can still be quoted; the report names the window and the quoted line.
* Bad, because a review run with no chat and no `--request` file no longer judges intent at all; it says so.
* Neutral: a ruling typed in a session whose project is not the reviewed project is still refused (found while
  reviewing the plan; not in this decision).

### Confirmation

`tests/test_request_v4.py` (19 tests, each naming its harm), and one live re-review of the analyst trial's list with
the person's answers in the chat.

## Pros and Cons of the Options

### Every caller passes the person's words verbatim

* Bad, because every new caller must get it right, and the one being reviewed still chooses what goes in.

### Keep `--ask` and the Request section, and only warn

* Bad, because the trial's miss happens exactly as before; a warning does not find the missing need.

## More Information

Knowledge pages: `fresh-reviewers`, `evidence-before-verdict` (fresheyes `knowledge/reviewing-work/`). The window
started at 6 messages before the first touch and was raised to 12 before release, after a note that an analyst's talk
can run longer than 6 real messages before it writes the list.
