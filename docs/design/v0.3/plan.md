# fresheyes v0.3: the plan

**Status: Proposed (2026-12-03)** · Owner: the owner · Last checked: 2026-12-03

Built on branch `build/v0.3` from `main` (v0.2.0). Each step is small, tested, and committed on its own.

| # | Step | Done means |
|---|---|---|
| 1 | Dependency (spec 1) | the two manifest lines; `claude plugin validate` passes; README names it |
| 2 | Setting and session (spec 3 "Session", 6) | `learn_step` in both places; `session` stored; old tests pass |
| 3 | The step (spec 3) | output, chat line, report section, learn-waiting.json; its tests pass |
| 4 | `fresheyes learned` (spec 4) | both forms and every exit-2 case tested |
| 5 | Stop reminder (spec 5) | blocks once, then passes; other sessions ignored |
| 6 | Guide and weekly (spec 2, 7) | guide text; both shares and rule rows tested |
| 7 | Review | the code reviewed by fresheyes at level medium; Blockers and Majors fixed |
| 8 | Proof | the live practice-skill test: skill fixed and case written in 3 of 3 runs; a clean-profile install shows skill-creator installed and enabled; all tests pass |
| 9 | Release | version 0.3.0, tag, push, install verified; then the owner's CLAUDE.md line is shortened to chat corrections only |
