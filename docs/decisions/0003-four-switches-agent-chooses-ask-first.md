---
status: accepted
date: 2026-12-03
decision-makers: the owner
---

# Four switches for the person, per-review choices for the agent, automatic review asks first

## Context and Problem Statement

Up to v0.4.0 the hub (plugboard's `/hub`) showed 32 fresheyes settings: a model and an effort for each of five steps,
process limits, round caps and more. The owner, looking at it: "what is this discovery? Fixer, break, cost… deadline
per process, turns per process?"; "whatever the user needs, put this on the user-facing. Whatever the model can
control, give that ability to the model, let the model decide". Automatic review was on by default and ran a review in
the background whenever a file of a known kind was written: "it should not be that automatic… It should be tell you
you wrote this file… ask the user… It should not irritate you on day-to-day work". And a new kind of review could only
be added by writing two files by hand: "how do I add these new files to it?… it can ask me something like 'Let's
configure that'".

## Decision Drivers

* The person sees only what a person decides: whether reviews start by themselves, whether they confirm the level, and
  the most expensive model and effort they allow.
* What the agent can judge per piece of work (level, checks, model, effort) is the agent's choice, within the
  person's limits.
* Reviewing needs thinking: "you can use opus model with medium or high… most of the time for reviewing".
* Nothing the person set before breaks (Hyrum's Law): old hub values and every settings-file key keep working.
* A review never starts by itself unless the person turned that on.

## Considered Options

* Four hub switches, per-review `--model`/`--effort` choices capped by two of them, automatic review asks first by
  default, and `fresheyes add-kind` driven by the agent's interview (chosen)
* Keep the 32 switches, grouped and better explained
* Hide every setting; the agent decides everything

## Decision Outcome

Chosen option: "Four hub switches…", because it puts on the page only what the person decides and lets the agent
match the review to the work, while the caps keep cost in the person's hands. Details: `docs/design/v0.4.1/plan.md`
and `docs/design/spec.md` (Settings, On the hub, The front door, Automatic review).

### Consequences

* Good, because the hub shows four switches a person understands without knowing fresheyes' internals.
* Good, because a written file is never reviewed without the person's yes, unless they set `auto_review` to `on`.
* Good, because a new kind of review is one interview and one command, checked before it is kept.
* Bad, because reviewers on opus cost more per review than on sonnet; the owner chose quality for reviewing.
* Bad, because the other settings now live only in settings files; the README lists each one, but a person must edit
  a file to change them.
* Neutral: a value set on the hub for a field that is no longer there is still read, so nothing changes until the
  person sets it in a settings file.

### Confirmation

The v0.4.1 tests (auto_review ask, the caps, the four fields, add-kind), and a live check that a clean install loads,
the hub shows four switches, and a light review runs.

## Pros and Cons of the Options

### Keep the 32 switches, grouped and better explained

* Good, because nothing moves.
* Bad, because the person must still understand processes, turns and steps to use the page, which is what the owner
  asked to end.

### Hide every setting; the agent decides everything

* Good, because the page is empty.
* Bad, because the person loses control of cost and of whether reviews start by themselves.

## More Information

Knowledge pages: Front door (a small door), Hyrum's Law (old values keep working), Label (values live in settings),
from the owner's knowledge bank. The four asks in the owner's words are in the plan's Request section.
