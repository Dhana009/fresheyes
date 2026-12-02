---
type: Reference
title: "Excerpt: The Standard of Code Review (Google Engineering Practices)"
description: "Use when checking what the reviewing-work ideas cite from Google's reviewer guide on when to approve. Quotes on approving once a change definitely improves code health even if it is not perfect, no perfect code, nits that are not mandatory, and not letting a change sit."
tags: [reference, reviewing-work, code-review, approval, google, pass-bar]
generated: { by: "claude-code/claude-opus-5-5", at: "2026-12-02T18:00:00Z" }
sources:
  - id: original
    resource: https://google.github.io/eng-practices/review/reviewer/standard.html
    title: "Google Engineering Practices Documentation, The code reviewer's guide: The Standard of Code Review. CC BY 3.0"
---

# Excerpt: The Standard of Code Review (Google Engineering Practices)

Quotes from Google's public guide for code reviewers, fetched 2026-12-02. The guide is published under CC BY 3.0 (per its repository).

## The standard

> "reviewers should favor approving a CL once it is in a state where it definitely improves the overall code health of the system being worked on, even if the CL isn't perfect."

> "there is no such thing as 'perfect' code—there is only better code."

> "Instead of seeking perfection, what a reviewer should seek is continuous improvement."

> "Reviewers should not require the author to polish every tiny piece of a CL before granting approval."

## Disagreements and nits

> "Don't let a CL sit around because the author and the reviewer can't come to an agreement."

"Nit:" marks "a point of polish that they could choose to ignore"; it signals "it's not mandatory for the author to resolve it in this CL."
