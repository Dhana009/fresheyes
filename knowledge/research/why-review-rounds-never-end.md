# Why review rounds never end

**Status:** Draft · **Owner:** The owner · **Last checked:** 2026-12-02

**For:** The owner, and any agent designing the review plugin (Elephant-Goldfish: one writer, fresh one-perspective reviewers, a synthesizer, fix, review again)
**What:** why a write, review, fix, review-again loop keeps finding new problems instead of converging, and what is known to make it converge: 12 web searches, 14 pages, 4 papers the author had already saved (not shipped), and our own three review rounds of the review-plugin design
**Why:** The owner: "Each round fixes some and adds some more. That is the actual problem… because all these are models… that's what we have to research"; "we have to look for a real solution because this is the actual problem we have to solve… when you do the review, this will keep on hitting us". This is problem P-053 "Review rounds never end" (the author's agent-failures research (not shipped), P-053 row).

How to read the marks: **(abstract)** means only the abstract page was read; **(secondhand)** means the claim comes from a search summary or someone else's write-up, not the source itself; **(vendor)** means a company reporting on its own product. Search rows S1086–S1112 in the author's search log (not shipped). This file builds on `what-goes-wrong-when-agents-review.md` (same folder) and does not repeat it.

## 0. Our own case, in numbers

Five fresh EGM reviewers, three rounds, on the first review-plugin design (not shipped; summarised in `../references/study-notes/review-plugin-rounds.md`). Between rounds the author rewrote the whole document.

| | Round 1 | Round 2 | Round 3 |
|---|---|---|---|
| Design length | 235 lines | 411 lines (+75%) | 441 lines (+7%) |
| Raw findings (before merging duplicates) | about 95 | about 70 | about 55 |
| Earlier findings resolved | – | 16 of 29 (55%) | 10 of 36 (28%) |
| Earlier findings still open | – | 13 (12 of them "partly") | 26 |
| New findings (Blocker / Major / Nit) | 29 (8 / 14 / 7) | 23 (2 / 12 / 9) | 25 (2 / 14 / 9) |
| What the reviewers were given | design, asks, research, 2 rule files | + the round-1 report | + causes.md, the round-1 and round-2 reports |

Sources: the headers of `goldfish_review_report.md`, `_round2.md`, `_round3.md` and `causes.md` of the first review-plugin design (not shipped; summarised in `../references/study-notes/review-plugin-rounds.md`).

What the numbers show:

- **Raw findings fell (95 → 70 → 55) and Blockers fell (8 → 2 → 2), but new deduplicated findings did not (29 → 23 → 25).** The loop was converging on the most serious problems and not on the total count.
- **The document grew by 75% in one rewrite.** Every new line is new ground to review.
- **Fixes were made at the exact spot named.** causes.md: "each finding was answered with a sentence at the spot it named, so the named part was fixed and the part next to it was not (12 of the 13 are 'partly')". In round 3, 0 of the 4 written causes were fully removed.
- **Nobody can now say how many round-3 findings sit on rewritten text and how many on text that never changed.** The round-1 version was overwritten, so there is no diff (causes.md, "Lesson for the plugin itself").

## 1. Why the loop does not converge (causes, ranked by evidence)

### 1.1 Each reviewer run finds only some of the problems, and a different some each time (strongest evidence)

- **Most of what a re-review "finds" was there all along.** In Anthropic's code-review loop, "about 59%" of what the reviewer kept flagging "was code that had been there since the reviewer's first pass. The reviewer was rarely finding new bugs, it was finding a few more old ones each round." One PR ran "more than fifty rounds of review and fixes overnight" ([claude.dev](https://claude.dev/blog/solving-code-review-at-anthropic/), vendor; excerpt in `sources/anthropic-solving-code-review-excerpt.md`).
- **The same reviewer, same code, temperature zero, still answers differently.** Four models each reviewed 70 Java commits, with every prompt run five times (21,000 responses): "even with temperature minimized, LLM responses varied to different degrees". Per-question consistency ranged from 0.53 (GPT-4o mini) to 1.00 (Llama 3.2 90B); GPT-4o averaged about 0.72, close to the 0.71 agreement between human raters ([Klishevich et al. 2025, arXiv 2502.20747](https://arxiv.org/html/2502.20747); the averages were worked out by the fetch tool from the paper's Table 4).
- **Pooling runs finds more, with fast-falling returns.** Ten identical runs on one codebase gave 243 distinct locations, of which only 56 appeared in every run; 3 runs caught about three-quarters of the 10-run union and 5 runs about 86% (arXiv 2609.05335, secondhand: the abstract page did not show these numbers). In a security benchmark, 80 of 161 unmatched finding signatures appeared in only 1 of 5 runs, while about 85% of real hits recurred in all five ([Snyk VulnBench JS, arXiv 2606.15762](https://arxiv.org/pdf/2606.15762), secondhand). Pooling all runs of one model gave 26.7% recall, above its best single run ([PROBE, arXiv 2610.35987](https://arxiv.org/pdf/2610.35987), secondhand).
- **Cursor used this on purpose.** Bugbot's first design ran "eight bug-finding passes, each with a randomized diff order", because "each pass received a different ordering of the diff, which nudged the model toward different lines of reasoning" ([Cursor, Building a better Bugbot, 2026-01-15](https://cursor.com/blog/building-bugbot), vendor).
- **Our case:** each round started five fresh reviewers. If one round of five catches part of the problems, the next five catch a partly different part, and the "new" findings are partly old ones not caught before. The 59% figure is the only measured share; ours cannot be measured without the round-1 snapshot.

### 1.2 Fixing changes things that were already right

- **Models damage correct work more often than they repair broken work.** On C++ programs, with no history between steps and up to 100 turns: "the rate of repair of buggy programs is less than that of the damage to correct programs". With one-bug-per-turn search/replace edits, a correct program sent back for fixing was broken 29.3% (Gemini 2.5 Flash-Lite) and 42.4% (Qwen2.5-7B) of the time at temperature 0. The authors' summary: "LLMs are overeager to find (pseudo-)bugs, causing correct programs to fail" ([Wang-Lin, Isopoussu and Mahon 2026, "If It's Not Buggy, Don't Fix It", arXiv 2609.10123](https://arxiv.org/html/2609.10123v1)).
- **Oscillation is measured there.** Loops where "the same changes are added and removed again ad infinitum", including "a cycle where the loop is cycling between a correct and incorrect state infinitely"; "SRBs [search/replace blocks] induce significantly more cycles than whole-edits" (same paper). The previous report listed oscillation as "not found"; this is the first measured case, in code, with two small models.
- **Improving one aspect can worsen another.** Self-Refine: "in multi-aspect feedback tasks like Acronym Generation… the output quality can vary during iteration with improvement in one aspect but decline in another aspect" ([Madaan et al. 2023, arXiv 2303.17651](https://arxiv.org/pdf/2303.17651), section on iterations). Our five lenses (zoom-out, design, comprehension, readiness, structure) are five aspects pulling on one document.

### 1.3 Each fix adds new ground to review

- **Complexity rises across rounds when an evaluator pushes.** "Implementation complexity also tended to increase across rounds, with the generator reaching for more ambitious solutions in response to the evaluator's feedback"; also "I regularly saw cases where I preferred a middle iteration over the last one" ([Anthropic, harness design for long-running apps](https://www.anthropic.com/engineering/harness-design-long-running-apps), vendor; saved at the author's saved copy of the page line 83).
- **Regenerating a whole output can add faults the original did not have.** Constrained-generation researchers: "regeneration may introduce new violations that were not present in the original output", so they edit only the faulty spans (secondhand: a search summary; it listed [LaSEr-Edit, arXiv 2407.00740](https://arxiv.org/html/2407.00740) as the source, not confirmed).
- **But for code, whole-file rewrites cycled less than small edits** (1.2 above). The evidence on "rewrite versus targeted edit" is mixed; what is not mixed is that new text needs reviewing and unchanged text should not need it again.
- **Our case:** 235 → 411 lines in one rewrite. Answering a finding often meant adding a table, a state machine or a threat model, each of which the next round reviewed for the first time.

### 1.4 The writer repairs its own work without an outside signal, in its own session

- **Self-correction alone makes answers worse.** GPT-4 on GSM8K: 95.5 → 91.5 → 89.0 over two self-correction rounds; gains reported elsewhere "vanish when oracle labels are not available" (Huang et al., ICLR 2024, the author's saved copy of the paper lines 26, 68–69, Table 3; [arXiv 2310.01798](https://arxiv.org/abs/2310.01798)).
- **A model fixes an error it is shown as someone else's, but not the same error as its own.** Across 14 open-source models, a "64.5% Self-Correction Blind Spot": "models correct external errors but fail on identical internal ones"; appending "Wait" cut it by 89.3% ([Tsui, Self-Correction Bench, arXiv 2507.02778](https://arxiv.org/abs/2507.02778), abstract).
- **A second review helps only in a fresh session.** 30 documents with 150 planted errors: review in a fresh session scored F1 28.6% against 21.7% for a second review in the same session (p < 0.001); "a second review helps only when it happens in a fresh session" ([Song, Cross-Context Review, arXiv 2603.12123](https://arxiv.org/abs/2603.12123), abstract; single author; v2 says the edge over two other conditions came from run 1 only).
- **Self-repair is limited by the quality of the feedback.** "self-repair is bottlenecked by the model's ability to provide feedback on its own code"; gains "are often modest… and are sometimes not present at all" ([Olausson et al., ICLR 2024, arXiv 2306.09896](https://arxiv.org/abs/2306.09896), abstract). GPT-4's own explanations were wrong in 32 of 80 cases against 7 of 80 for humans (same paper, secondhand).
- **This is why "resume the existing session and ask it to fix" did not work.** The resumed session reads the work as its own (blind spot, self-attribution bias in the earlier report), has no outside check, and its explanation of what went wrong is the weak link.

### 1.5 The writer fixes the named spot, not the cause

- **Misread information is the most common root cause of agent failures.** In 57.9% of 1,184 failed terminal runs the needed information was there but ignored or misread (Zhao 2026, Table II, the author's saved copy of the paper; summarised in the author's agent-failures research (not shipped) C2.2).
- **Anthropic's reviewer rule exists for this.** "Flag the class of bug, so the author fixes every instance, not one line" (claude.dev, vendor).
- **Our case:** 12 of 13 repeats were "partly" fixed, the named part only (causes.md). The four causes (R1–R4) are assumptions behind many findings; answering findings one by one leaves the assumption in place, so it produces new findings next round.

### 1.6 The goalposts move

- **Sending work back to reviewers invites new objections.** An editor on second-round review: re-using the first reviewers meant "implicitly asking them to find new issues to comment on", and bringing in new reviewers meant "I moved the goalposts" ([Heard, Scientist Sees Squirrel, 2022-06-21](https://scientistseessquirrel.wordpress.com/2022/06/21/lets-stop-usually-with-the-second-round-of-review/)). The journal norm: no new major issues in later rounds except problems "your changes created, or something serious they missed the first time" ([NIHR guide](https://www.dementiaresearcher.nihr.ac.uk/how-to-respond-to-reviewers/), secondhand).
- **An evaluator's scores drift unless anchored.** Anthropic calibrated its evaluator "using few-shot examples with detailed score breakdowns", which "reduced score drift across iterations" (harness design, vendor, saved file line 75). A stricter scoring prompt alone lowered scores by 0.04 to 0.23 points ([Who Drifted, arXiv 2606.15474](https://arxiv.org/pdf/2606.15474), secondhand).
- **Our case (a reading, not a measurement):** each round's reviewers were handed more material (round 3 read the two earlier reports and causes.md) and judged against the five standards plus everything raised before. No study was found that measures LLM reviewers getting stricter round by round.

### 1.7 No stopping rule, so the loop runs by habit

- **"Unaware of termination conditions" is a named failure mode.** MAST FM-1.5: "Lack of recognition or understanding of the criteria that should trigger the termination of the agents' interaction, potentially leading to unnecessary continuation"; 12.4% of failures (the author's saved copy of the paper lines 71, 975–977; [arXiv 2503.13657](https://arxiv.org/abs/2503.13657)).
- **Anthropic named their own habit.** "We'd gotten used to running several rounds by default, since each pass catches something new" (claude.dev, vendor).
- **Perfection is not a stop condition.** "there is no such thing as 'perfect' code—there is only better code" ([Google eng-practices, The Standard of Code Review](https://google.github.io/eng-practices/review/reviewer/standard.html)).

### 1.8 More rounds of argument bring agreement, not correctness

- **Debate gains come early, then flatten or fall.** Most of the gain is in the first one to three rounds; on StrategyQA more debate rounds lowered accuracy ([arXiv 2502.19130](https://arxiv.org/pdf/2502.19130)); disputed cases ending in a wrong consensus rose from 14.2% at round 1 to 23.9% at round 3 ([arXiv 2604.07667](https://arxiv.org/html/2604.07667)) (all secondhand, search summary only).
- **Debate is no better than plain resampling at equal cost.** At 9 responses, debate scored 83.0 on GSM8K against 88.2 for self-consistency (Huang Table 7, saved paper).
- **Refinement has diminishing returns.** Self-Refine scores per iteration (y0 → y1 → y2 → y3): code optimisation 22.0 → 27.0 → 27.9 → 28.8; sentiment reversal 33.9 → 34.9 → 36.1 → 36.8; constrained generation 29.0 → 40.3 → 46.7 → 49.7; "the marginal improvement naturally decreases with more iterations" (Madaan et al. 2023, Figure 4, PDF read).

## 2. What makes review converge

| Solution | Evidence | Cost and risk | Source |
|---|---|---|---|
| **Discover once, widely:** several reviewer samples on the same text, union the findings, merge duplicates | 3 runs ≈ 75% and 5 runs ≈ 86% of a 10-run union (secondhand); pooled runs beat the best single run (26.7% recall, secondhand); Cursor ran 8 shuffled passes | N times the tokens (multi-agent ≈ 15× chat, earlier report); a union also collects one-off false findings (80 of 161 unmatched signatures appeared in 1 of 5 runs, secondhand) | arXiv 2609.05335; [PROBE](https://arxiv.org/pdf/2610.35987); [Cursor](https://cursor.com/blog/building-bugbot); [Snyk](https://arxiv.org/pdf/2606.15762) |
| **Keep only findings that recur or pass a check** (vote across passes, or a validator) | Cursor dropped bugs flagged by one pass only, then a validator; resolution rate 52% → over 70% across 40 experiments (vendor; not split by change) | Real but rare problems found by one pass get dropped; a competitor says voting is tuned against false alarms, not for recall (secondhand) | [Cursor](https://cursor.com/blog/building-bugbot); earlier report, Refute-or-Promote |
| **Freeze the finding list after discovery; later rounds only check the repairs** | Anthropic: no repeats of posted findings, diff-only re-review; an editor judges whether concerns were addressed and re-reviews only when he "genuinely can't judge", which he puts at under 10% of revisions | A real old problem missed in round 1 is not found by the loop. Needs a separate, non-blocking sweep (Anthropic runs nightly reviews over existing code) | [claude.dev](https://claude.dev/blog/solving-code-review-at-anthropic/); [Heard 2022](https://scientistseessquirrel.wordpress.com/2022/06/21/lets-stop-usually-with-the-second-round-of-review/) |
| **Review only the changed region for new problems** | "Diff-only re-review after the first few passes"; 59% of re-flags were old code (vendor) | A fix can break text outside its diff (a reference elsewhere now wrong); needs a way to name what each change touches | [claude.dev](https://claude.dev/blog/solving-code-review-at-anthropic/) |
| **Late finds are logged, not blocking** (unless the change caused them or they are serious misses) | ISO FDIS: comments "noted for future consideration"; "Technical changes to an approved FDIS are not allowed" (secondhand); journal norm, same two exceptions (secondhand) | A late real Blocker ships unless the exception is used; the exception needs a rule (evidence, not opinion) | ISO/IEC Directives Part 1 via search; [NIHR](https://www.dementiaresearcher.nihr.ac.uk/how-to-respond-to-reviewers/) |
| **A pass bar fixed before review** (what "done" means, and which severities block) | Anthropic's generator and evaluator agreed a "sprint contract" ("what 'done' looked like") before work; Sprint 3 had 27 criteria; Google: approve once the change "definitely improves the overall code health… even if the CL isn't perfect"; Nits are "not mandatory"; NASA: a review is complete when all review item discrepancies (RIDs) have an agreed disposition (secondhand) | Writing the bar costs time up front; a bar set too low passes weak work; one set too high never passes | [harness design](https://www.anthropic.com/engineering/harness-design-long-running-apps); [Google](https://google.github.io/eng-practices/review/reviewer/standard.html); NPR 7123.1 via search |
| **Round cap, then step back** | Cap of 3 then "reconsider the approach": PRs needing 5+ rounds 8.9% → 1.5%, mean reviews to pass 2.08 → 1.32 (vendor); Self-Refine gains mostly in the first iteration; debate gains in rounds 1–3 (secondhand) | Work can stop with known problems; the cap number is a guess, not derived | [claude.dev](https://claude.dev/blog/solving-code-review-at-anthropic/); [Self-Refine](https://arxiv.org/pdf/2303.17651) |
| **Estimate what is left from reviewer overlap** (capture-recapture) | Used on inspections since 1992 to decide whether to re-inspect; the Mh-JK estimator is best "for 4 reviewers and more"; "most estimators underestimate"; re-inspection data are best combined with the first | Assumes independent reviewers; LLM reviewers are correlated (pairs agree about 60% of the time when both are wrong, earlier report), so the estimate will be too low; never tested on LLM reviewers | [Petersson, Thelin, Runeson, Wohlin 2004](https://wohlin.eu/jss04-1.pdf) |
| **Repairs checked in a fresh session, with an outside signal where possible** | Fresh-session review F1 28.6% vs 21.7% same-session; blind spot 64.5%; GPT-4 self-correction 95.5 → 89.0 without outside feedback | One extra session per check; a fresh session lacks the writer's context and can flag things that are fine (missing-context false positives, earlier report) | [arXiv 2603.12123](https://arxiv.org/abs/2603.12123); [arXiv 2507.02778](https://arxiv.org/abs/2507.02778); Huang 2023 |
| **Fix the cause and the class, not the spot** | "Flag the class of bug, so the author fixes every instance" (vendor); our 12 of 13 "partly" repeats; misread information is 57.9% of failed runs | Finding the cause costs a step (the plugin's cause finder); a wrong cause leads to a wrong broad fix | [claude.dev](https://claude.dev/blog/solving-code-review-at-anthropic/); causes.md; Zhao 2026 |
| **Do not send correct parts back to be "fixed"; detect cycles** | Damage to correct code up to 42.4% per pass; cycles "ad infinitum"; the study stopped a chain when a state repeated | Needs a snapshot per round to see a repeat; "correct" must be decided by a check, not by the fixer | [arXiv 2609.10123](https://arxiv.org/html/2609.10123v1) |
| **A person decides when it is good enough** | Editor: "I should be able to judge whether the authors have responded appropriately"; IETF: consensus when "all issues are addressed, but not necessarily accommodated"; Google: "Don't let a CL sit around" | Takes the person's time; he cannot judge technical detail (the owner's rule), so the plugin must give him a decision, not a list | [Heard 2022](https://scientistseessquirrel.wordpress.com/2022/06/21/lets-stop-usually-with-the-second-round-of-review/); [RFC 7282](https://www.rfc-editor.org/rfc/rfc7282.html); [Google](https://google.github.io/eng-practices/review/reviewer/standard.html) |

Counter-evidence to keep in view:

- **Targeted edits are not proven safer than rewrites.** In code, whole-file edits damaged and cycled less than search/replace edits (arXiv 2609.10123). What the evidence supports is keeping a snapshot and a diff, and reviewing only the diff, whatever the edit style.
- **Freezing the list means some real problems surface late.** Anthropic still runs a separate nightly review; journals still allow serious first-round misses. A freeze needs an exit for those, or it hides bugs.
- **Voting and fresh sessions both cut noise and some real findings with it.** No source gives the recall lost.

## 3. What this means for a review plugin

1. **Split the loop into two kinds of round.** Round 1 is discovery: several reviewers, more than one sample if the work is large, union, merge, then a vote or check (1.1; Cursor, Anthropic). Later rounds are repair checks, not new discovery (claude.dev: no repeats, diff-only).
2. **Freeze the finding list at the end of discovery.** Each later round answers one question per frozen finding: resolved or not, with the changed lines quoted (Heard: judge whether concerns were addressed; claude.dev 59%).
3. **Review only what changed for new problems, and only at Blocker or Major.** New findings must cite changed lines; findings on unchanged text are "late" (claude.dev diff-only; journal norm "problems your changes created").
4. **Late finds do not block, with one exit.** Logged for later, unless a Blocker with a run-it check behind it (ISO "noted for future consideration"; Refute-or-Promote in the earlier report).
5. **Write the pass bar before the first review, and keep it fixed for the cycle.** Which severities block, what "done" means; reviewers get the frozen bar, not a growing pile of past reports (sprint contract; Google "improves overall code health"; calibration "reduced score drift").
6. **Check repairs in fresh sessions; never resume the writer's session to review or self-fix.** (Cross-Context Review 28.6% vs 21.7%; blind spot 64.5%; Huang.)
7. **Keep a snapshot of every round and refuse whole rewrites inside a cycle.** A rewrite starts a new cycle with a new discovery round, as a journal treats "essentially a different manuscript" (Heard). The snapshot also makes cycles visible (arXiv 2609.10123) and lets the cause finder see a diff (causes.md lesson).
8. **Stop by rule:** pass when every frozen Blocker and Major is resolved and the diff review finds no new Blocker or Major; otherwise stop at round 3 and ask the person to step back (claude.dev cap; Self-Refine and debate gains are early). Track rounds-to-pass, share resolved per round and late-find rate (Anthropic tracks rounds-to-pass beside recall).
9. **Optionally, estimate what is left** from how much the reviewers overlap in discovery, as a warning sign only, since LLM reviewers are not independent (Petersson 2004; correlated errors).

## Open / not found

- How many of our round-3 findings sit on rewritten text and how many on unchanged text: cannot be counted, the round-1 snapshot was overwritten.
- A record of the earlier "resume the existing session and ask it to fix" attempt: not found in the first review-plugin design's records; the explanation above comes from the literature only.
- Any study measuring LLM reviewers getting stricter round by round (severity drift): not found.
- A controlled study of targeted edits versus full rewrites for documents in a review loop: not found; the code study points the other way.
- Capture-recapture with LLM reviewers: not found; untested.
- The numbers for pooled runs (arXiv 2609.05335, PROBE, Snyk), the debate studies, ISO, NASA and the NIHR guide are secondhand; their pages were not opened or did not show the figures.
- The recall lost by voting or by freezing the list: no source gives it.

## Read next

- [claude.dev, How the Claude Code team does code review](https://claude.dev/blog/solving-code-review-at-anthropic/): the only first-hand report of a loop that stopped converging and what fixed it.
- [arXiv 2609.10123, If It's Not Buggy, Don't Fix It](https://arxiv.org/html/2609.10123v1): the first measured damage and cycle rates for repeat fixing.
- [Heard 2022, Let's stop (usually) with the second round of review](https://scientistseessquirrel.wordpress.com/2022/06/21/lets-stop-usually-with-the-second-round-of-review/): how a human editor ends the loop.
- `what-goes-wrong-when-agents-review.md` (this folder): reviewer biases, subagent problems and the first "what helps" table.

**If something is wrong:** the source wins; fix this file and say so in the author's search log (not shipped).
