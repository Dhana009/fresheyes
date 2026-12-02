# fresheyes review, cycle 1, round 1: the one list

**Documents:** docs/design/design.md and docs/design/spec.md
**Date:** 2026-12-02 · **Mode:** REVIEW, find once widely · **Pass bar (fixed for the cycle):** Blocker and Major block; Nits do not.

## Counts

| Severity | Count |
|---|---|
| Blocker | 4 |
| Major | 39 |
| Nit | 15 |
| **Total** | **58** |

**Reviewers that ran (8, all returned):** egm-design A and B, egm-zoom-out A and B, egm-comprehension A and B,
egm-implementation-readiness A and B. Each got the same file list and nothing about earlier rounds.

**How this list was merged:** findings that mean the same thing are one entry. "Found by" counts the runs that reported
it (out of 8). Where runs gave different severities, the entry takes the one the pass-bar definitions support.
The synthesizer checked these research claims against the files before writing them down: the Anthropic chart covers
four changes made together, Cursor dropped single-pass bugs, Tsui's 64.5% is a blind-spot gap, and the bank topic holds
13 pages plus index.md.

---

## Blockers

### F1. The round cap and the cause step fire on the same event, so G3 and G2 cannot both hold
* **Severity:** Blocker · **Found by:** 8 of 8
* **Where:** spec.md, "States" and "Settings"; design.md, "4. A fix that fails twice…" and "5. Three rounds, then the person"
* **Quote:** "| `checking` | a finding's repair fails `repeat_limit` times | `waiting_for_cause` |" / "| `checking` | round `round_cap` ends without a pass | `waiting_for_person` ("step back and reconsider") |" / "| `waiting_for_cause` | a complete cause entry is accepted | `fixing` (that finding's count starts again) |"
* **What is wrong:** Round 1 is discovery, so the first fix check happens in round 2. With the defaults (`repeat_limit` 2, `round_cap` 3), the second failed repair can only come at the end of round 3. That is the same moment the cap fires. Two rows fire on one event, and the table does not say which one wins.
  * If the cause path wins, the accepted cause goes back to `fixing`, and the next check is round 4. The design says "After three rounds in a cycle, fresheyes starts no fourth".
  * If the cap wins, the cause step never leads to a checked fix.
  * The spec's own example is dated "(cycle 1, round 3)".
* **Why it matters:** With the default settings, the promise "only then is the next fix checked" can never be kept inside a cycle. The builder cannot write one consistent state machine and has to choose which goal to break.

### F2. Blocking findings raised after round 1 have no id, no item, no state row and no way to be fixed
* **Severity:** Blocker · **Found by:** 8 of 8
* **Where:** spec.md, "States", "Formats" (frozen list) and "The processes code starts" (break checker row); design.md, "1. Find once, widely"
* **Quote:** "| `checking` | every blocking finding fixed or ruled away, no blocking finding in the changes | `passed` |" / "each with an id `c<cycle>-r1-<perspective>-<n>`" / "a late Blocker moves the cycle to `fixing` with that finding added to the list" / "The list is frozen for the cycle."
* **What is wrong:**
  * No row covers the common case where every listed fix holds but the break checker finds a blocking problem in the changed text.
  * The id scheme covers round 1 only. The break checker has no perspective and no checklist, yet merge drops "a finding with an unknown item".
  * Nothing says whether these findings join the list, how the author marks them with `decide`, or whether a fix checker ever checks them.
  * Adding a late Blocker "to the list" contradicts "frozen". The late-Blocker transition is not in the table, and a late Blocker found in round 3 needs a round 4.
  * The break checker does not see the list, so it can report an open frozen finding again as a new one.
* **Why it matters:** "Did the fix break anything?" is one of the loop's two core questions, and its blocking answer has nowhere to go. Once any such finding is raised, the cycle cannot reach `passed`.

### F3. Rewrites and new cycles have no limit, so the never-ending review comes back one level up
* **Severity:** Blocker · **Found by:** 8 of 8
* **Where:** design.md, "Risks and mitigations"; spec.md, "States" and "Settings" (`rewrite_share`)
* **Quote:** "| The author rewrites to escape the list | a rewrite starts a new cycle with a full round 1 | none |" / "| any | the work is rewritten (more than `rewrite_share` of its lines changed) | a new cycle, `finding` |" / "| `passed` or `closed_unresolved` | the work changes and is ready again | a new cycle, `finding` |"
* **What is wrong:**
  * A new cycle resets the frozen list, the round count and the failed-repair counts, and starts a full discovery. Nothing limits the number of cycles or hands repeated rewrites to the person.
  * A rewrite is allowed from "any" state, including `waiting_for_cause` and `waiting_for_person`. So rewriting escapes both the cap and the cause step.
  * The baseline for `rewrite_share` is not given (the round-1 copy or the previous round, counted per round or added up). If measured from the start of the cycle, honest fixes to a 40-line document can cross 0.5 and silently restart the cycle. If measured per round, changing 49% each round avoids it.
  * Nothing says whether open frozen findings carry into the new cycle.
* **Why it matters:** The first design's failure was "a document rewritten every round". Under this design that becomes cycle 1, 2, 3 and so on. G2 holds for each cycle on its own, but P-053 is not solved, and "What is left: none" is false.

### F4. The person's rulings lead to undefined states, so the cycle's only exit cannot be built
* **Severity:** Blocker · **Found by:** 8 of 8
* **Where:** spec.md, "States", "Formats" (Ruling) and "The front door"
* **Quote:** "| `waiting_for_person` | the person rules: uphold, overrule, answer, close, one more round | the matching state |"
* **What is wrong:**
  * "The matching state" is not given for any of the five rulings.
  * "uphold" could mean the finding or the contest.
  * "answer" (the reply to `ask_person`) has no field for the answer text in `{"finding","ruling"}`, and nothing says how it becomes a cause entry.
  * "close" could mean `closed_unresolved` or `passed`.
  * "one more round" contradicts "starts no fourth", has no command token and no limit, and nothing says whether it resets failed-repair counts.
  * "close" and "one more round" act on the cycle, yet `rule` takes only a finding.
* **Why it matters:** At the cap, the person is the only way the loop ends, apart from the 7-day timeout. As written, the builder has to invent that whole half of the state machine.

---

## Majors

### F5. The state table mixes the cycle's state with single findings' states
* **Severity:** Major · **Found by:** 8 of 8
* **Where:** spec.md, "States"; design.md, "4. A fix that fails twice…"
* **Quote:** "| any | a contest is marked | `waiting_for_person` for that finding |" / "When one finding's repair fails twice, the cycle stops for it"
* **What is wrong:** The table and the round record (`"state"`) hold one state per cycle, but these rows put one finding into a waiting state. Nothing says:
  * whether the other findings keep moving through `fixing` and `checking`;
  * whether a contest counts as "marked" for "the author has marked every blocking finding";
  * whether one contest left for `person_timeout_days` closes the whole cycle.
* **Why it matters:** The builder has to choose between a state per finding and a state per cycle. The two choices change round counting, the pass rule and when the cycle ends.

### F6. `incomplete` has no way out
* **Severity:** Major · **Found by:** 6 of 8
* **Where:** spec.md, "States"
* **Quote:** "| `finding` or `checking` | a process missing or malformed after retries | `incomplete` (rerun the round) |"
* **What is wrong:** No row leaves `incomplete`. Nothing says who reruns the round, whether the rerun counts toward `round_cap`, whether reruns are limited, or whether partial round-1 answers are kept. "An edited record fails closed" has no state either.
* **Why it matters:** A perspective that keeps timing out loops forever, and the cycle never reaches "passed, or with the person" (G2).

### F7. Only the person can rule, but nothing makes that true
* **Severity:** Major · **Found by:** 8 of 8
* **Where:** spec.md, "The front door", "Formats" and "Files"; design.md, "What is locked, and what is not"
* **Quote:** "| `rule <finding> <ruling>` | the person, through the hook only | records a ruling |" / "(recorded only from the person's typed `/fresheyes rule c1-r1-ears-4 uphold`)" / "only the person's own typed message records a ruling"
* **What is wrong:**
  * The author's session can run `bin/fresheyes rule` through Bash, and nothing tells a hook call from a Bash call. An environment variable or flag can be copied. Yet phase 4 tests "a ruling from Bash is refused".
  * There is no `/fresheyes` command file; Files lists only `commands/review.md`. Nothing says how the hook passes the typed message to the program.
  * `rule` takes no `<target>`, but ids such as `c1-r1-ears-4` repeat across every target.
* **Why it matters:** The design lists this as Locked, but the spec gives no mechanism that makes it so, and a ruling can land on the wrong work.

### F8. The absence check has no words to look for
* **Severity:** Major · **Found by:** 8 of 8
* **Where:** spec.md, "Formats" (Discovery answer)
* **Quote:** "An absence finding has `"quote":null` and `"absence":{"what":"a check under line 7","where":"after line 7"}`; code checks the named words are not in the work."
* **What is wrong:** `what` describes something missing in free prose. It holds no literal words, so code has nothing to search for, and the check either always passes or wrongly drops findings.
* **Why it matters:** The phase-2 test "an absence naming present words is dropped" cannot be built. The Risks table's "evidence checked by code" does nothing for absence findings.

### F9. No rule says when two findings are duplicates, or how runs that disagree are merged
* **Severity:** Major · **Found by:** 8 of 8
* **Where:** design.md, "1. Find once, widely"; spec.md, "Build phases and tests" (phase 2)
* **Quote:** "code merges their answers into one list: it checks each finding's item and evidence, removes duplicates and sorts by severity" / "duplicates from two runs merge into one"
* **What is wrong:** Nothing says:
  * what makes two findings duplicates (same item, same line, an overlapping quote, or similar wording);
  * which severity or evidence survives when duplicates differ;
  * how conflicting item verdicts combine (pass in one run, fail in another);
  * how a quote is matched (exact, or with whitespace and markdown normalised);
  * how the `<n>` in ids is ordered.
* **Why it matters:** Merging builds the one frozen list. Two builders would merge differently, and the size of the list, and so the cost of every later round, depends on the guess.

### F10. The Cursor citation supports a vote the design does not use, so false findings go onto the frozen list
* **Severity:** Major · **Found by:** 4 of 8
* **Where:** design.md, "1. Find once, widely"
* **Quote:** "Cursor's reviewer ran eight passes, each with the diff in a different order, and treated an issue that several passes flagged as a stronger signal"
* **What is wrong:** The excerpt also says "Bugs flagged by only one pass were dropped; a validator model checked for false positives". The research's advice is "union, merge, then a vote or check", and it warns that a union "also collects one-off false findings (80 of 161 … in 1 of 5 runs)". fresheyes keeps the whole union with no vote or validator, and the only code check is that the quote exists. The Risks table leaves this out. The list can hold up to 9 × 10 = 90 findings.
* **Why it matters:** The source is cited for the opposite of what is built. Each false finding must be either "fixed", which risks the damage the design itself cites, or contested to the person.

### F11. The late-Blocker exception drops the evidence condition its own source requires
* **Severity:** Major · **Found by:** 6 of 8
* **Where:** design.md, "3. Check the fixes; do not discover again"; spec.md, "States"
* **Quote:** "shown in the report, kept for the next cycle, not blocking unless it is a Blocker."
* **What is wrong:** The cited page `late-finds-noted` says "unless it is a Blocker with evidence a check can run". The research (§3 item 4) says "a Blocker with a run-it check behind it" and "the exception needs a rule (evidence, not opinion)". The design keeps only the severity label. It also does not say how code decides that text is "untouched".
* **Why it matters:** Any reviewer can reopen the frozen list by calling a late find a Blocker. That brings back severity inflation and the moving goalposts the freeze exists to stop, and the page cited does not say what the design says.

### F12. The inputs of the break checker and the fix checker are not defined, and the two documents disagree on the count
* **Severity:** Major · **Found by:** 8 of 8
* **Where:** design.md, "3. Check the fixes" and "Risks and mitigations"; spec.md, "The processes code starts"
* **Quote:** "One check of the changed text only." / "| break checker | each later round, once per changed region | the changed text and what it links to, the pass bar; not the list | findings in the changed text; late finds outside it |" / "| fix checker | each later round, once per finding marked "fix" | that finding, the text before and after |"
* **What is wrong:**
  * The design says one break check per round; the spec says one per changed region.
  * "Changed region" (a diff hunk? how close must two hunks be to merge?) and "what it links to" (for prose or code) are not defined.
  * A checker that sees only the changed text has no defined way to report late finds "outside it".
  * Nothing says how the fix checker finds "the text before and after" once line numbers move, or whether a finding found fixed in round 2 is checked again in round 3.
* **Why it matters:** Neither check can be built as written. The Risks row "the break check sees the changed lines and their links" rests on something undefined.

### F13. What happens at the process caps is not defined (`max_runs`, `max_findings`, parallel runs, time budget)
* **Severity:** Major · **Found by:** 8 of 8
* **Where:** spec.md, "Settings"; design.md, "How many reviewers, and when they start"
* **Quote:** "| `max_runs` | most processes in one round | 9 |" / "| `max_findings` | findings listed per process | 10 |" / "later rounds start one small check per fixed finding plus one for the changed text"
* **What is wrong:**
  * A later round needs one fix check per fixed finding plus the break checks. That can far exceed 9, since round 1 can produce up to 9 × 10 findings. A kind with more than three perspectives at 3 runs also exceeds 9 in round 1. Nothing says whether the controller queues, truncates, refuses or goes `incomplete`.
  * Nothing says which 10 findings a process keeps, and a finding dropped in the only discovery round can come back only as a non-blocking late find.
  * Nothing says whether processes run in parallel. Nine processes in a row at 300 s each, plus retries, is 45 minutes or more, against truescribe's 900 s per stop (decisions.md A6) and its 1000 s background-hook limit (truescribe decision 0015).
* **Why it matters:** If the cap skips findings, they are never checked and the cycle cannot pass. If it queues them, the cap does not do what its name says. And a gated round can time out.

### F14. "Looser" is not defined for any setting, so "only stricter" cannot be built
* **Severity:** Major · **Found by:** 8 of 8
* **Where:** spec.md, "Settings"; design.md, G5
* **Quote:** "a project value looser than the layers below is ignored and listed in the report." / "Objects merge key by key; lists are replaced"
* **What is wrong:**
  * No direction is given for most keys. Is a higher `round_cap` or `repeat_limit` looser or stricter? The same question applies to `rewrite_share`, `max_runs`, `max_findings`, `deadline_s`, a cheaper model or lower effort, `paths`, `deny_paths`, `read_paths`, `kind_order` and `by_size`.
  * Because lists are replaced, a project can drop perspectives, which is looser, through the merge rule itself.
  * A project could set `pass_blocking` to Nit, but the design says "Nits never block".
  * G5 also lets each project set "model and effort", which may clash with "stricter only".
  * Settings can change mid-cycle. Only `settings_hash` is stored, and nothing says what happens when it changes.
* **Why it matters:** G5 and the phase-5 test "a project setting cannot loosen" cannot be built without a direction for each key.

### F15. Other plugins, users and projects have no place to put their own kinds and perspectives
* **Severity:** Major · **Found by:** 7 of 8
* **Where:** spec.md, "Settings" and "Files"; design.md, G5 and G6
* **Quote:** "an installed plugin's `fresheyes/settings.json`" / "G6 (A3). One front door and documented formats, so other plugins, truescribe first, use it and add their own kinds."
* **What is wrong:**
  * Nothing says how fresheyes finds installed plugins' folders, or what order several plugins' layers merge in.
  * Perspectives exist only under `defaults/`, and no setting points at a perspective file.
  * Kinds exist both as `defaults/kinds/*.json` and as `kinds.<kind>.*` settings, with no rule for which wins. That also contradicts "A setting is defined only in the settings table here".
* **Why it matters:** G5 (setting perspectives) and G6 (others add their own kinds, A3) have no path a builder can build.

### F16. Calibration is undefined and fails open: an uncalibrated install passes everything
* **Severity:** Major · **Found by:** 8 of 8
* **Where:** spec.md, "Settings" and "Build phases and tests" (phase 5); design.md, "Risks and mitigations"
* **Quote:** "| `calibration_threshold`, `calibration_min_samples` | when a perspective counts toward the verdict | 0.9, 10 |" / "an uncalibrated perspective is shown, not counted" / "each perspective measured against marked examples before it counts"
* **What is wrong:**
  * Nothing says what 0.9 measures (precision, recall or agreement, per item or per perspective), what a marked example holds, who marks the examples, where results are stored, or whether shipped perspectives arrive calibrated.
  * If none counts, the merged list has no blocking finding, and "| `finding` | the merged list has no blocking finding | `passed` |" passes the work. A new user kind without 10 marked examples never blocks.
  * The cited research reports per-question consistency as low as 0.53, so 0.9 may never be reached.
  * Calibration is not an owner ask and rests on no knowledge page (G8).
* **Why it matters:** A fresh install could pass every piece of work without a real check. That contradicts the fail-closed stance used everywhere else.

### F17. Three of the four first kinds, and most perspective content, are not specified
* **Severity:** Major · **Found by:** 7 of 8
* **Where:** design.md, "Kinds, perspectives and the knowledge" and "Moving truescribe onto it"; spec.md, "Formats"
* **Quote:** "The first version ships truescribe's three document kinds (decision records, design documents and character files) and requirements lists."
* **What is wrong:**
  * The spec defines only the `requirements` kind.
  * The three truescribe kinds have no paths, gate, perspectives, checklist ids, pass bar, size table or `assumptions_from`. Nothing says whether they come from truescribe's standards, which "truescribe keeps", or are copied.
  * `intent` and `whole-list` have checklist ids only, with no questions.
  * No perspective has its rules, role or what-to-look-for written.
  * Shipping truescribe's kinds inside fresheyes also ties the base plugin to one client, when G6's extension path would avoid that.
* **Why it matters:** The builder would have to write the review content, which is design work. Phase 6 depends on it.

### F18. The phase-6 test "same verdicts" cannot pass, and it disagrees with the design's switch rule
* **Severity:** Major · **Found by:** 8 of 8
* **Where:** spec.md, "Build phases and tests" (phase 6); design.md, "Moving truescribe onto it"
* **Quote:** "truescribe's own documents get the same verdicts before and after" / "The old reviewer stays behind a setting until fresheyes passes on truescribe's own documents"
* **What is wrong:**
  * The design itself assumes runs differ "even at temperature zero", and fresheyes judges differently from truescribe's old reviewer on purpose (frozen list, late finds, other perspectives). No tolerance is given.
  * The two documents give two different switch criteria.
  * No truescribe files, setting name or default are listed.
* **Why it matters:** The switch the owner asked for ("Move to the new one") is either blocked for good or the test gets quietly weakened.

### F19. "Their words" can come from a file the author writes, and capture is unspecified
* **Severity:** Major · **Found by:** 8 of 8
* **Where:** design.md, "Fresh eyes, kept fresh" and "What is locked"; spec.md, "Formats" (Card) and "Files"
* **Quote:** "Their words (the request, captured from the person's own messages, never typed by the author)" / `"their_words":{"source":"goal.md","text":"…"}`
* **What is wrong:**
  * The only example takes the request from `goal.md`, which the author's session can edit.
  * The "request and ruling capture" hook is only named. Nothing says which message counts as the request, what happens when there are several, how a message is tied to a target, where it is stored, or what happens when `/review` runs in a later session or for a kind with no goal file.
* **Why it matters:** The intent check (A8) and the Locked claim "the request come[s] from code, not the author" both depend on this. As specified, the author controls it.

### F20. The hash chain does not detect a deliberate edit
* **Severity:** Major · **Found by:** 6 of 8
* **Where:** design.md, "What is locked, and what is not"; spec.md, "Build phases and tests" (phase 4)
* **Quote:** "**Detected, not prevented:** an edit to a past round's record (each record holds the hash of the one before)."
* **What is wrong:** The chain has no key and no outside anchor. Anyone who edits a record can recompute every later hash, and the "Not locked" shell-script route allows exactly that. The hash algorithm, what is hashed and the first `prev_hash` are not given, and "an edited record fails closed" has no recovery path.
* **Why it matters:** The security claim says more than the design provides. As written, the chain catches only careless edits.

### F21. The Anthropic figure is credited to two changes; the source reports four made together
* **Severity:** Major · **Found by:** 8 of 8 (4 called it Nit)
* **Where:** design.md, "5. Three rounds, then the person"
* **Quote:** "Anthropic's round cap with changed-text-only re-review cut work needing five or more rounds from 8.9% to 1.5%"
* **What is wrong:** The excerpt lists four "convergence changes" made together: a round cap, diff-only re-review "after the first few passes", flagging the class of bug, and no repeated findings. The page `round-cap-step-back` itself says "the post does not split which change did which". It is also a vendor figure.
* **Why it matters:** This is the evidence offered for G2's cap, and it claims more than the cited files support. Under the pass bar, a false claim is Major.

### F22. Half the pass bar has no format, and the severities are never defined for reviewers
* **Severity:** Major · **Found by:** 3 of 8
* **Where:** design.md, "0. The pass bar comes first"; spec.md, "Formats" (Kind, Card)
* **Quote:** "the checklist items that apply and the lowest severity that blocks (default Major; Nits never block)" / `"pass_bar":{"blocking":"Major"}`
* **What is wrong:** Neither the kind file nor the card has a field for which checklist items apply. Blocker, Major and Nit are not defined anywhere a reviewer receives them.
* **Why it matters:** The pass bar is fixed per cycle and everything rests on it. Undefined grades bring back the drift the freeze is meant to stop.

### F23. The build phases do not each leave fresheyes working
* **Severity:** Major · **Found by:** 6 of 8
* **Where:** spec.md, "Build phases and tests"
* **Quote:** "Each phase leaves fresheyes working and tested" / "| 2 | round 1: runs by size, …" / "| 5 | kinds, settings layers, calibration, `check`, the knowledge copy |"
* **What is wrong:**
  * Phase 2's "runs by size" needs a kind's `by_size` and settings, which arrive only in phase 5.
  * Phase 5's calibration then silently changes the verdicts of phases 2 to 4.
  * Phase 3 hands over to the person, but rulings arrive only in phase 4.
  * Phase 1 tests "a killed process makes the round `incomplete`" before rounds exist.
* **Why it matters:** The claim is false, and a builder following the order hits gaps in phases 2 and 3.

### F24. The design calls its loop "the one the owner agreed", but changes the agreed 3 runs per perspective without saying so
* **Severity:** Major · **Found by:** 8 of 8 (3 called it Nit)
* **Where:** design.md, "Context and scope", "Overview: the loop", "1. Find once, widely" and "How many reviewers…"; spec.md, "Formats" (Kind)
* **Quote:** "the loop below is the one the owner agreed after the flat-handover example" / "from one run of two perspectives for a small change to three runs each for a large one" / "Each perspective runs in several fresh processes over the whole work"
* **What is wrong:** decisions.md records the agreed loop as "find once widely (3 fresh runs per perspective, one frozen list)". The defaults use 1 run below 40 lines and 2 below 300, and drop a perspective for small work. The owner's separate "depends on the amount of work" decision may justify this, but the design never says it departs from the agreed loop, or how the two decisions fit. "Several fresh processes" is false for `"runs":1`.
* **Why it matters:** This is a claim about the owner's decision that the record does not support as written.

### F25. Asks A8 and A10 are traced to no goal, and intent is guaranteed only for requirements
* **Severity:** Major · **Found by:** 6 of 8
* **Where:** design.md, "Context and scope" and "Goals and non-goals"
* **Quote:** "each goal below names the asks it answers."
* **What is wrong:** No goal names A8 (an intent perspective, "are you going towards intended goal") or A10 (learn from claude-mods' review mods); A10 appears nowhere. Intent appears only in the requirements kind, and nothing requires every kind, including truescribe's three, to have an intent check.
* **Why it matters:** One of the owner's explicit asks is untraced and may go unmet.

### F26. G8 is claimed but not met: several rules name no knowledge page, and the shipped copy breaks its sources
* **Severity:** Major · **Found by:** 4 of 8
* **Where:** design.md, "Kinds, perspectives and the knowledge" and G8; spec.md, "Files" and "Formats" (Cause entry)
* **Quote:** "Every rule above names the knowledge page it rests on; the plugin ships those pages" / "`knowledge/reviewing-work/` (copy of the bank topic)" / "Checked: NASA C.4 asks for one subject and one predicate (knowledge: ears)"
* **What is wrong:**
  * These rules name no page: "How many reviewers…", "What is locked", "Moving truescribe", settings layering, calibration, the 7-day timeout and the 0.5 rewrite share.
  * There is no `ears` page in `reviewing-work/`, and the research has no NASA source.
  * The bank pages cite `/references/...` paths outside the topic, so a copy of the topic alone breaks every source link.
  * Several excerpts are "all rights reserved", and the study notes are private, yet they would be redistributed in a public plugin.
* **Why it matters:** G8 is the owner's own decision, and the design says it is met when it is not.

### F27. The state folder is never located, and "the only place fresheyes writes" contradicts the spec
* **Severity:** Major · **Found by:** 8 of 8
* **Where:** spec.md, "Formats", "Settings" and "The front door"; design.md, "2. The author fixes…" and "Cross-cutting concerns"
* **Quote:** "**The frozen list** `<state>/cycle-1/list.json`" / "Never settable: … the state folder as the only place fresheyes writes" / "A SessionStart hook writes its path to `~/.claude/fresheyes/front-door.json`"
* **What is wrong:**
  * `<state>` is never located: per project or per user, and laid out per target or not. `cycle-1/list.json` has no target, so two targets would collide.
  * Nothing says where the per-round copies, `reviews.jsonl`, decisions, rulings, cause entries and the lock are stored, or how "kept out of git by default" is done.
  * fresheyes also writes run folders and `front-door.json` outside the state folder, so a "never settable" rule is broken by the spec itself.
* **Why it matters:** The write-lock hook, the per-round diffs, the hash chain and the privacy claim all depend on a path nobody has defined.

### F28. Privacy says the state folder is masked, but the spec masks reports only, and masking the copies would break the diffs
* **Severity:** Major · **Found by:** 4 of 8
* **Where:** design.md, "Cross-cutting concerns"; spec.md, "Settings"
* **Quote:** "the state folder holds quotes of the work, is kept out of git by default, and masks lines that look like secrets" / "| `secret_patterns` | regular expressions masked in reports |"
* **What is wrong:** The controller keeps a full copy of the work every round in the state folder, and the spec does not mask it. Masking those copies would change the text that quote checks and before/after fix checks run on.
* **Why it matters:** Either the privacy claim is false, or evidence checking breaks. The builder has to pick.

### F29. Nothing says how the installed tool knows the phase-1 isolation test passed
* **Severity:** Major · **Found by:** 4 of 8
* **Where:** spec.md, "The processes code starts" and "The front door" (Errors)
* **Quote:** "The exact form of the read-scope rules (absolute or project paths) is settled by phase 1's hidden-marker test; until it passes, fresheyes refuses to review (fails closed)." / "isolation not proven (phase-1 test not passed)"
* **What is wrong:** A build-time test is used as a run-time precondition. Nothing says whether the installed plugin runs a self-test, when (per install, per `claude` version) or where it records the result. The form of the read-scope rules is also left to the builder.
* **Why it matters:** The exit-2 check cannot be built, so every install would either always refuse or never refuse.

### F30. An allow list may not limit read-only tools, and the cited test never checked read scope
* **Severity:** Major · **Found by:** 1 of 8
* **Where:** spec.md, "The processes code starts"
* **Quote:** "--settings <file with permissions.allow for the read scope only>"
* **What is wrong:** Read, Grep and Glob do not ask for permission, so a `permissions.allow` list does not obviously limit them. A scope limit probably needs deny rules or a working-folder bound. truescribe's hidden-marker test checked that CLAUDE.md does not leak in, not read scope.
* **Why it matters:** The build is gated on this test ("refuses to review"). If the mechanism is wrong, phase 1 may never pass.

### F31. The isolation assumption claims more than its source tested
* **Severity:** Major · **Found by:** 4 of 8
* **Where:** design.md, "Context and scope" (Assumptions); spec.md, "The processes code starts"
* **Quote:** "A reviewer started as a separate `claude -p` process in safe mode carries none of the author's chat, CLAUDE.md, plugins or hooks (reported: truescribe decision 0005, checked with a hidden-marker test on Claude Code 2.1.332)."
* **What is wrong:**
  * Decision 0005's hidden-marker test covers only the person's CLAUDE.md. The plugins and hooks part comes from reading the docs, and 2.1.332 is the version of the docs read, not a tested build.
  * Phase 1 re-tests read scope, not this isolation.
  * The spec sets `FRESHEYES_INNER=1` "so fresheyes' own hooks stay silent", which implies hooks can run inside, against the assumption, and the design does not explain this.
* **Why it matters:** G4, fresh eyes, rests on this assumption, and its claimed evidence is stronger than the source.

### F32. `--effort` and `--settings` are not in truescribe's command, and no test checks them
* **Severity:** Major · **Found by:** 4 of 8
* **Where:** spec.md, "The processes code starts"; design.md, "Fresh eyes, kept fresh"
* **Quote:** "--model <model> --effort <effort> --settings <file with permissions.allow for the read scope only>" / "The exact command, taken from truescribe's, is in spec.md."
* **What is wrong:** truescribe's `model.py` builds neither `--effort` nor `--settings`. The only evidence for setting effort (decisions.md A12) is about the Agent tool, not `claude -p`, and phase 1 tests neither flag.
* **Why it matters:** If a flag is unsupported, every process fails and every round is `incomplete`, and A12 goes unmet with nothing to catch it.

### F33. The 64.5% figure is a blind-spot gap, not a miss rate
* **Severity:** Major · **Found by:** 5 of 8
* **Where:** design.md, "4. A fix that fails twice…" and "Alternatives considered"
* **Quote:** "because models miss 64.5% of errors shown as their own" / "a model misses most errors shown as its own"
* **What is wrong:** The Tsui excerpt (abstract only) reports "a 64.5% Self-Correction Blind Spot" across 14 open-source non-reasoning models: "models correct external errors but fail on identical internal ones". That is the gap between the two conditions, not a 64.5% miss rate.
* **Why it matters:** The research is misstated.

### F34. The author still fixes in its own session, which is the part the owner reported failing, and the design does not say so
* **Severity:** Major · **Found by:** 1 of 8
* **Where:** design.md, "Non-goals" and "Alternatives considered"
* **Quote:** "here the author fixes, because the author knows the reasons" / "**Resume the author's session to fix and re-check:** … It lost on G4."
* **What is wrong:** decisions.md records the owner's report: "resuming the existing session and asking it to fix, and that is the problem we have to solve". Research §3 item 6 says "never resume the writer's session to review or self-fix". The design moves only the checking out of the author's session. The fixing stays, and G4 covers checking only. The design presents the alternative as rejected and never argues why fixing in the author's session is now safe.
* **Why it matters:** The owner named this as the earlier failure, so the design needs to state this part and justify it, not hide it.

### F35. The `turn_end` gate is unspecified, and who owns it contradicts itself
* **Severity:** Major · **Found by:** 6 of 8
* **Where:** design.md, "How many reviewers…" and "Moving truescribe onto it"; spec.md, "Files", "Settings" and "The front door"
* **Quote:** "or a kind's gate fires (for truescribe's documents, the end of a turn that changed them)" / "`hooks/hooks.json` (gate, …)" / "truescribe's turn-end hook calls fresheyes for its documents" / "exits 0 (done), 1 (failing or waiting) or 2 (error)"
* **What is wrong:**
  * Nothing says which hook event fires the gate, how the changed files are found, whether it blocks the turn, or what its timeout is.
  * In Claude Code hooks, exit 2 blocks and exit 1 does not. Passed straight through, a failing review would not hold the turn, while an internal error would. The spec says nothing about translating the codes.
  * Nothing says what the gate does in `fixing` before decisions are marked, or whether each fixing turn uses up a round.
  * fresheyes' own hooks and truescribe's hook both claim the gate.
  * truescribe has since moved to a background `asyncRewake` review with per-session ownership (decisions 0015 and 0016), and neither document accounts for that.
* **Why it matters:** G7 and the truescribe move depend on the gate, and phase 6 could bring back problems truescribe has already fixed.

### F36. Size is measured on the whole work, so a one-line edit after a pass starts a full discovery
* **Severity:** Major · **Found by:** 3 of 8
* **Where:** design.md, "How many reviewers…"; spec.md, "Formats" (Kind) and "States"
* **Quote:** "from one run of two perspectives for a small change to three runs each for a large one" / `{"max_lines":40,…}` / "| `passed` or `closed_unresolved` | the work changes and is ready again | a new cycle, `finding` |"
* **What is wrong:** `by_size` is keyed on the line count of the whole work, not the size of the change. Under a `turn_end` gate, a one-line edit to a 400-line document after `passed` starts a new cycle with 9 discovery runs. That repeats the "fresh full review every round" the design rejected, now across cycles.
* **Why it matters:** This contradicts G7 and the owner's "you don't need to launch hundreds of people for every single change".

### F37. "Every format with one literal example" is false: several answers and all schemas are missing
* **Severity:** Major · **Found by:** 2 of 8
* **Where:** spec.md, intro, "Formats", "The front door" and "Files"
* **Quote:** "every format with one literal example"
* **What is wrong:** These have no example or schema:
  * the break-checker answer, including the late-find shape;
  * the cause-finder answer;
  * every `--json-schema` file, and where they live;
  * the prompt files for the fix checker, break checker and cause finder;
  * the JSON each command prints, and `front-door.json`;
  * a full `settings.json`;
  * the calibration `examples/` format;
  * the severity enum.
* **Why it matters:** G6 promises "documented formats" for other plugins, and the builder has to invent these contracts.

### F38. `<target>`, the unit that owns a cycle, is never defined
* **Severity:** Major · **Found by:** 2 of 8
* **Where:** spec.md, "The front door"
* **Quote:** "| `review <target>` | author, gate | runs the next step of the cycle |"
* **What is wrong:** A target could be a file, a folder or the set matched by `paths`. If the work spans several files, `max_lines`, "lines changed" and `rewrite_share` are ambiguous.
* **Why it matters:** The cycle, the state and the list all hang off this unit.

### F39. No implementation language, runtime or test framework is chosen
* **Severity:** Major · **Found by:** 2 of 8
* **Where:** spec.md, "Files"
* **Quote:** "`fresheyes/` (controller, run, cards, check, merge, states, cause, calibrate, settings, state)"
* **What is wrong:** The spec gives no language, versions, dependencies, entry point or test framework. truescribe is Python, but the spec never says fresheyes must be.
* **Why it matters:** The builder is left with a basic design choice.

### F40. The tests that depend on a model cannot run deterministically, and key paths have no test
* **Severity:** Major · **Found by:** 2 of 8
* **Where:** spec.md, "Build phases and tests" and "Settings"
* **Quote:** "a fixed finding is not reported again; a new problem in changed text is found" / "each test names the harm it prevents"
* **What is wrong:**
  * No fake-model harness is given. truescribe's tests use a `model_command` setting (decision 0005), and fresheyes' settings have no such key.
  * These paths have no test: contests and rulings, `person_timeout_days`, late Blockers, cap-versus-cause order, `max_runs` overflow, `max_findings`, secret masking, `effort_cap`, per-step model choice, `ask_person`, and a second plugin adding a kind.
  * The listed tests do not name the harm they prevent, as the spec claims they do.
* **Why it matters:** The phases cannot be proven done.

### F41. "Offered to the next cycle's round 1" is undefined and may feed reviewers past reports
* **Severity:** Major · **Found by:** 3 of 8
* **Where:** spec.md, "States"
* **Quote:** "Late finds are kept in the cycle's record and offered to the next cycle's round 1"
* **What is wrong:** "Offered" could mean added straight to the next frozen list, or shown to the discovery reviewers. Showing them contradicts the research: "reviewers get the frozen bar, not a growing pile of past reports" (why-review-rounds-never-end §3 item 5).
* **Why it matters:** A builder may well build the anti-pattern the design exists to remove.

### F42. The cause-entry flow is open: rejection, storage, and an author-only check
* **Severity:** Major · **Found by:** 6 of 8 (4 called it Nit)
* **Where:** spec.md, "Formats" (Cause entry); design.md, "4. A fix that fails twice…"
* **Quote:** "Proposal: c1-cause-1 · accepted" / "The author writes the cause entry; code checks every field is there"
* **What is wrong:**
  * Nothing gives the proposal id scheme, the values besides "accepted", or what happens if the author rejects the cause finder's proposal.
  * Nothing says where proposals and entries are stored, or what `assumptions_from:"Assumptions"` points at.
  * The "Checked" field is written and judged by the author alone, and code checks only that it exists.
* **Why it matters:** The builder has to invent the flow, and the author can get past the cause step on form alone, against G4's fresh-eyes rule.

### F43. The run folder is called empty but holds the work, and the knowledge paths sit outside the read scope
* **Severity:** Major · **Found by:** 2 of 8
* **Where:** spec.md, "The processes code starts" and "Formats" (Card)
* **Quote:** "The working folder is a fresh empty run folder outside the project." / `"touch_only":["/abs/run/r1/requirements.md"]` / `"knowledge":["/abs/plugin/knowledge/reviewing-work/find-once-widely.md"]`
* **What is wrong:** The card points at a copy inside the run folder, so the folder is not empty. Nothing says what is copied, when, or how quoted locations map back to project paths. The card's knowledge paths are in the plugin folder, outside `touch_only`.
* **Why it matters:** Either the reviewer cannot read its inputs, or the read scope is wider than the card says, which undermines the isolation test.

---

## Nits

### F44. The knowledge topic holds 13 pages, not twelve, and `evidence-before-verdict` is never named
* **Severity:** Nit · **Found by:** 7 of 8
* **Where:** design.md, "Names used here"
* **Quote:** "holds the twelve pages this design rests on"
* **What is wrong:** the knowledge bank's `reviewing-work/` topic (copied to `knowledge/reviewing-work/`) holds 13 pages (12 ideas and the case `three-review-rounds`) plus `index.md`. The page behind code's evidence check, `evidence-before-verdict`, is never named.

### F45. Small inconsistencies in the front door and the round record
* **Severity:** Nit · **Found by:** 5 of 8
* **Where:** spec.md, "Formats" (Round record) and "The front door"
* **Quote:** `"state":"failing"` / "exits 0 (done), 1 (failing or waiting) or 2 (error)" / "lock held"
* **What is wrong:**
  * `failing` is not a state in the table.
  * The exit codes do not cover `incomplete`, `waiting_for_cause` or `closed_unresolved`.
  * "Lock held" names a lock defined nowhere: what it guards, where it lives and when it is released.

### F46. The card is called "the five labels" but has seven keys
* **Severity:** Nit · **Found by:** 2 of 8
* **Where:** spec.md, "Formats" (Card)
* **Quote:** "**Card** (stdin; the five labels):"
* **What is wrong:** The example adds `pass_bar` and `knowledge`. A discovery reviewer is also handed `find-once-widely.md`, which does not help it judge the work.

### F47. The Wang-Lin damage figures are quoted without their narrow conditions
* **Severity:** Nit · **Found by:** 4 of 8
* **Where:** design.md, "Assumptions" and "3. Check the fixes"
* **Quote:** "correct programs sent back for fixing were broken 29.3% to 42.4% of the time"
* **What is wrong:** These are search/replace rates for two small models on C++, for correct programs sent to be "fixed". The same excerpt gives 9.9 to 16.5% for whole-file edits. Without the conditions, they read as a general rate for documents.

### F48. Terms a fresh reader cannot resolve
* **Severity:** Nit · **Found by:** 2 of 8
* **Where:** both files, several sections
* **Quote:** "(NASA: "one subject and one predicate")" / "(Zhao 2026; knowledge page `failed-repair-to-cause`)" / "MAST lists "unaware of termination conditions""
* **What is wrong:** These are never expanded, defined or linked: EARS, NASA C.4, MAST, Zhao 2026, CL, P-053, C4.2, safe mode, "gate", the card's five labels, Unfold, the analyst, onsamepage. "The flat-handover example" is mentioned before it is explained.

### F49. Two citation pointers point at the wrong place
* **Severity:** Nit · **Found by:** 2 of 8
* **Where:** design.md, "Non-goals" and "Context and scope"
* **Quote:** "(the agent-failures research, C4.2)" / "It is his problem P-053, "Review rounds never end", which the field shares (the agent-failures research)"
* **What is wrong:** "Checks outside the worker's reach" is C4.3; C4.2 is about hard blocks routed around when they check words, which describes fresheyes' own lock. The P-053 row is in `notes/what-goes-wrong-with-agents/q5-dj-vs-field.md`, not the linked file.

### F50. Klishevich measures consistency, not different subsets of problems
* **Severity:** Nit · **Found by:** 1 of 8
* **Where:** design.md, "Assumptions"
* **Quote:** "A reviewer run sees part of the problems and a different part each run: model code reviews vary between runs even at temperature zero (Klishevich et al. 2025"
* **What is wrong:** Klishevich measures answer consistency. The subset claim rests on other sources.

### F51. Say whether truescribe's working modules are ported or rewritten
* **Severity:** Nit · **Found by:** 2 of 8
* **Where:** spec.md, "Files"
* **Quote:** "`fresheyes/` (controller, run, cards, check, merge, states, cause, calibrate, settings, state)"
* **What is wrong:** truescribe already has `model.py` (process-group kill, inner-env guard, reply parsing), `settings.py`, `calibrate.py`, `state.py` and `controller.py` for the same jobs. The spec says only that the command is "taken from truescribe's", so bugs already fixed could come back.

### F52. `effort_cap` is settable at the user layer, against the owner's fixed cap
* **Severity:** Nit · **Found by:** 1 of 8
* **Where:** spec.md, "Settings"
* **Quote:** "| `effort_cap` | highest effort any step may use; user layer only | high |"
* **What is wrong:** decisions.md records "the owner's cap: effort never above high". A user-settable cap lets that be raised. If it is meant only as a default, the spec should say so.

### F53. `decide` and repeat fix checks are ambiguous
* **Severity:** Nit · **Found by:** 4 of 8
* **Where:** spec.md, "The front door" and "The processes code starts"
* **Quote:** "| `decide <target> <finding> fix\|contest --evidence TEXT` | author | records a decision |"
* **What is wrong:** It is unclear whether `--evidence` is required for `fix` or only for `contest`, and whether a finding found fixed in round 2 is checked again in round 3.

### F54. `/review` may clash with a built-in command, and an agent author cannot type it
* **Severity:** Nit · **Found by:** 2 of 8
* **Where:** design.md, "How many reviewers…"; spec.md, "The front door"
* **Quote:** "the author runs `/review`" / "`/review` and the `review` skill call it."
* **What is wrong:** Claude Code may already have a `/review` command (to be confirmed), so a plugin command could be shadowed or namespaced. "The author" is not among the defined names, and an agent session cannot type a slash command.

### F55. Timeouts: no process notices them, and `fixing` has none
* **Severity:** Nit · **Found by:** 3 of 8
* **Where:** spec.md, "States"
* **Quote:** "| `waiting_for_person` | `person_timeout_days` pass | `closed_unresolved` |"
* **What is wrong:** No long-running process exists, so the spec should say which command checks the timeout. No timeout leaves `fixing` or `waiting_for_cause`, so an on-request cycle whose author never runs `/review` again never ends.

### F56. "Rejects a renamed id" needs an id history that is not specified
* **Severity:** Nit · **Found by:** 1 of 8
* **Where:** spec.md, "Formats" (Perspective)
* **Quote:** "Ids are never reused; `fresheyes check` rejects a renamed id."
* **What is wrong:** Telling a renamed id from a removed one and an added one needs a stored list of past ids, and none is specified.

### F57. The observability figure has no command or field
* **Severity:** Nit · **Found by:** 2 of 8
* **Where:** design.md, "Cross-cutting concerns"
* **Quote:** "how often each cycle ends by round 1, 2, 3 or the person"
* **What is wrong:** No command or record field in spec.md produces this figure.

### F58. G2 cites A7, but the three-round cap comes from the loop decision
* **Severity:** Nit · **Found by:** 1 of 8
* **Where:** design.md, "Goals"
* **Quote:** "G2 (P-053, A7). A cycle ends: in passed, or with the person, within three rounds."
* **What is wrong:** A7 is the same-wall/cause rule. The cap comes from the owner's 2026-12-02 loop decision in decisions.md.
