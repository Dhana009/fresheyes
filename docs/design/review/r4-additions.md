# fresheyes, cycle 1, round 4: owner-approved additions

Date: 2026-12-03. Four parts the owner approved ([decisions.md](../decisions.md), last four rows), added after
the round-4 fixes ([r4-fixes.md](r4-fixes.md)). Line counts: design.md 340 → 376, spec.md 345 → 369 (60 together, the
limit for A–D).

| Part | File and section | Change |
|---|---|---|
| A | design step 2 | The fixer's size budget (card's Stop, `fixer_growth`, default 10%); why, from `fixes-add-surface` and cycle 1 (183 → 370 lines, 14 then 10 new findings); over budget → copy discarded, round `incomplete`. |
| A | spec processes, Card, Step prompts, States (fixer row), Settings, phase 3 | `stop.max_lines` = round copy's lines × (1 + `fixer_growth`); code checks it before write-back; `fixer_growth` 0.1 row; a test that an over-budget copy is discarded. |
| B | design Assumptions | How `bin/fresheyes` reads `userConfig` values is not checked; phase 1 checks it (fallback: SessionStart hook copies them). |
| B | design "Plugging into plugboard" (new) | Works alone; with plugboard (built on Plagemes' claude-mods, MIT) it says hello, every `userConfig` field is a switch on Home, waits notify the person; a TypeScript hooks module does the hub's part. |
| B | spec Settings (layers, `runs_per_perspective` row, "On the hub" paragraph), Files, phases 1 and 5 | `userConfig` is a layer below the user's folder; every on/off, number or word key is a field (`<step>_model`, `<step>_effort` up to `high`); `hooks/hub.ts` pastes `hub-client`, calls `hubHello` and `hubNotify` on `waiting_for_person`; tests with and without plugboard. |
| C | design "How others use it" (new, after Names) | Install, the one command, what the chat shows, where settings are, and a 3-row scope table (reviewers, fixer, the person) pointing to spec sections. |
| D | design Names (gate), "How others use it", "How many reviewers", "Not locked", plugboard section, Open questions | Automatic review back in v1 as `auto_review` (default on), same loop and cap, background hook with 1000 s; the matching Open questions line removed. |
| D | spec Kind (`gate`), front door table, Gates ("Automatic review"), Settings (`auto_review` row), Files (hooks), phase 4 | PostToolUse records targets, a quick Stop hook announces, an `asyncRewake` Stop hook runs one `review` per stop and wakes the writer on exit 1 or 3; it runs each step's processes at once so a round is at most three waves of `deadline_s` (900 s by default), and a wave that does not fit, or a kill, makes the round `incomplete`. |
