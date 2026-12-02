# fresheyes: the plan to finish, build, test and publish

**Owner:** The owner · **Run by:** the character-design lead session, on autopilot (the owner, 2026-12-03: "you do it, you test it, you build it, you test it, and then you publish it… Link to the cloud mods and test everything") · **Design:** [design.md](design.md) · **Contract:** [spec.md](spec.md) · **Decisions:** [../review-plugin/decisions.md](decisions.md)

| # | Step | Who | Done means (the proof shown, N of M) |
|---|---|---|---|
| 1 | Close the design review | fresh fixer | The owner ruled at the cap: no more design review rounds (the owner: "Don't get waste time on reviews unnecessarily… just follow it"). Every item of r4-results.md is fixed or a named test in spec.md's phases; the two lessons are in the design |
| 2 | Knowledge into the bank | bank writer (unfold-write) | pass-bar-first updated; nothing-new-during-a-review and the fresheyes case page added; validate.py --complete 0 errors; round-trip checked |
| 3 | Knowledge ships by default | lead | design and spec say the plugin ships the topic pages, the research and the cases, scrubbed of personal details, and each step's card names its pages |
| 4 | Repository and workspace | lead | public GitHub repo Dhana009/fresheyes (README, LICENSE, NOTICE crediting Google's EGM, Apache-2.0, and Plagemes' claude-mods, MIT), an Orca worktree for the builder |
| 5 | Build, phase by phase | builder agent (five-label card; spec.md phases 1–5) | each phase: its tests pass (count shown), the lead reruns them; a fake model for unit tests; one live run with real `claude -p` in phase 1 (the self-check) |
| 6 | Review of the code | fresh reviewers, the research loop | after the build: one wide round under a code bar (wrong behaviour, a spec rule with no test, security), a fresh fixer, then "is it fixed?" only; anything else is a test; cap 3, then the owner |
| 7 | Live test | lead | installed from the marketplace in a scratch project: `/fresheyes review` on a sample requirements file ends in passed or with the person; automatic review fires at turn end; with plugboard installed, `/hub` shows fresheyes' switches and a waiting cycle sends a notice |
| 8 | Publish | lead | tagged release v0.1.0; marketplace install line works from a clean session; plugboard's README lists fresheyes under "Features that plug in" |
| 9 | Report to the owner | lead | what was built, the test counts, the review result, the live-test screenshots, what is left for the next version |

**Frozen:** nothing new enters during steps 1–8; new asks go to the next-version list in the repository.
