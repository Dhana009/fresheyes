---
type: Reference
title: "Excerpt: the Elephant-Goldfish Model (Google)"
description: "Use when checking what the reviewing-work ideas cite about Google's Elephant-Goldfish Model: one long session that holds the design, and fresh reviewers with no conversation history that must explain it back and attack it."
tags: [reference, reviewing-work, elephant-goldfish, fresh-reviewers, design-review, google]
generated: { by: "claude-code/claude-opus-5-5", at: "2026-12-02T18:00:00Z" }
sources:
  - id: original
    resource: https://github.com/google/elephant-goldfish-model
    title: "Elephant-Goldfish Model plugin (Google, GitHub; Apache-2.0; \"not an officially supported Google product\"), and Dave Rensin, Elephants, Goldfish and the New Golden Age of Software Engineering (Medium, 2026-04-28)"
---

# Excerpt: the Elephant-Goldfish Model (Google)

Quotes from Google's open-source Elephant-Goldfish Model repository (Apache-2.0) and its founding article by Dave Rensin (https://medium.com/@drensin/elephants-goldfish-and-the-new-golden-age-of-software-engineering-c33641a48874), as recorded in the author's research note of 2026-10-24. Announcement: https://opensource.googleblog.com/2026/10/introducing-elephant-goldfish-model-plugin.html.

## What it is

- Elephant: "No code is written here; it is purely dedicated to design, intent, and capturing micro-decisions."
- Goldfish: "stateless, zero-context sessions used strictly to validate specifications"; they "read only the draft spec and live source code, without conversational bias."
- Review in three steps: a "Comprehension Check" (a goldfish must explain the design back, else "the document is ambiguous"), an "Antagonistic Review" by several goldfish, an "Implementation Readiness Check".
- Reviewer personas: Design Critic, Naive Reader, Tech Lead, Codebase Auditor, Structural Validator, Style Editor, Zoom Out Architect.
- "Thousands of Googlers use this plugin every day to ship production Google code." No quality or speed figures.
- No hooks are described: everything is skills, personas and documents (advice, not a lock).

## The founding article

- "AI models are eager to please… build very strict guardrails".

## Everyday example (the research note's own)

An architect draws the house plan (the elephant); then three strangers who never heard the conversation read only the plan. If they can't explain it back, the plan is unclear; if they find a missing staircase, it is fixed on paper, not after the walls are up. "The elephant remembers, the goldfish checks."
