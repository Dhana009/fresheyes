# What goes wrong when agents review agents' work

**Status:** Draft · **Owner:** The owner · **Last checked:** 2026-12-02

**For:** The owner, and any agent designing or running the review plugin (Elephant-Goldfish: one writer, fresh one-perspective reviewers, a synthesizer, contest or fix, stop and write the cause after the same point fails twice)
**What:** a small web check (12 searches, 10 pages, 3 papers the author had already saved (not shipped)) of how AI reviewers fail, what goes wrong when reviewers are spawned as subagents, what happens in review loops, and what is known to help
**Why:** The owner: "understand how important it is to review the work. This is very important"; "when your spannings are, what are the different issues we get"

How to read the marks: **(abstract)** means only the paper's abstract page was read; **(secondhand)** means the claim comes from a search summary or a third-party write-up, not the source itself; **(vendor)** means the company reports on its own product. Search rows S1064–S1085 in the author's search log (not shipped).

## 1. How LLM reviewers and judges fail

- **Position, length and self-enhancement bias, and weak reasoning, are the named four.** Zheng et al. list "position, verbosity, and self-enhancement biases, as well as limited reasoning ability", while GPT-4 still reaches "over 80% agreement, the same level of agreement between humans" ([arXiv 2306.05685](https://arxiv.org/abs/2306.05685), abstract). The 80% counts only non-tied votes: with ties and inconsistent votes counted it is 66% (GPT-4 vs experts) and 63% (human vs human) (secondhand, same paper via search summary).
- **Style moves new judges more than order does.** One 2026 study measured style bias at "0.76–0.92" against position bias "≤0.04" ([arXiv 2604.23178](https://arxiv.org/html/2604.23178v1), secondhand).
- **A judge favours its own model's writing.** Self-preference is "where an LLM evaluator scores its own outputs higher than others' while human annotators consider them of equal quality"; the authors find "a linear correlation between self-recognition capability and the strength of self-preference bias" ([Panickssery et al., arXiv 2404.13076](https://arxiv.org/abs/2404.13076), abstract). Later work says part of it vanishes once real quality is controlled ([arXiv 2608.18091](https://arxiv.org/html/2608.18091), secondhand).
- **A reviewer goes easy on work that sits in its own earlier turn.** Monitors "fail to report high-risk or low-correctness actions more often when evaluation follows a previous assistant turn" than when "the same action is evaluated in a new context presented in a user turn" ([Self-Attribution Bias, arXiv 2603.04582](https://arxiv.org/abs/2603.04582), abstract). This is the evidence for the goldfish's empty context.
- **Reviewers cave when pushed back on.** Models "are more likely to endorse a user's counterargument when framed as a follow-up", are more persuaded "when the user's rebuttal includes detailed reasoning… even when the conclusion of the reasoning is incorrect", and "are more readily swayed by casually phrased feedback" ([Kim and Khashabi, EMNLP 2025 Findings, arXiv 2509.16533](https://arxiv.org/abs/2509.16533), abstract). Search summary figures: plain assertion persuaded 84.5% of the time with a correction rate of only 17.1% (secondhand). For the plugin: when the writer contests a finding, a long argument can win even when it is wrong.
- **Verifiers rubber-stamp.** In MAST, "many existing verifiers perform only superficial checks, despite being prompted to perform thorough verification, such as checking if the code compiles or if there are leftover TODO comments"; incorrect verification is 9.10% of failures, no or incomplete verification 8.20%, premature termination 6.20% (the author's saved copy of the paper lines 474–490; [arXiv 2503.13657](https://arxiv.org/abs/2503.13657)).
- **Critics approve the first draft.** In one 2026 test-time scaling paper, critics often accept the first draft, so most questions stop after one feedback pass ([ATLAS, arXiv 2606.01667](https://arxiv.org/pdf/2606.01667), secondhand).
- **Many reviewers can agree on something that does not exist.** "ten dedicated reviewers unanimously endorsed a non-existent Bleichenbacher padding oracle in OpenSSL's CMS module"; "it was killed only by a single empirical test" ([Refute-or-Promote, arXiv 2604.19049](https://arxiv.org/abs/2604.19049), abstract, self-reported preprint).
- **Different models are wrong together.** "pairs of models agree on average about 60% of the time when both models are incorrect", where chance would give 1/3; "More accurate models have more correlated errors" (the author's saved copy of the paper lines 42–48, 78).
- **Nitpicks and invented findings.** Generative reviewers produce "irrelevant or overly strict comments, such as nitpicks and hallucinations" ([arXiv 2505.17928](https://arxiv.org/abs/2505.17928), secondhand: the abstract itself names only "reducing false alarm rates"). Most sampled functional false positives traced to the reviewer missing context (SWR-Bench, via [augmentcode guide](https://www.augmentcode.com/guides/ai-code-review-accuracy), secondhand, vendor). Atlassian built a detector for review comments not grounded in the change, from 2,000 production comments ([HalluJudge, arXiv 2601.19072](https://arxiv.org/html/2601.19072v3), secondhand).
- **Run-to-run inconsistency:** no number found. Anthropic found one judge call "the most consistent" (section 4).

## 2. Problems that come from spawning reviewer subagents

- **Cost.** "agents typically use about 4× more tokens than chat interactions, and multi-agent systems use about 15× more tokens than chats"; "token usage by itself explains 80% of the variance" on BrowseComp ([Anthropic, multi-agent research system](https://www.anthropic.com/engineering/multi-agent-research-system), vendor).
- **Too-thin briefs.** Early lead-agent instructions "often were vague enough that subagents misinterpreted the task", and subagents repeated each other's searches (same source).
- **Spawning too many, wandering.** Early versions were "spawning 50 subagents for simple queries" and "scouring the web endlessly for nonexistent sources"; they fixed it with written effort rules: "Simple fact-finding requires just 1 agent with 3-10 tool calls" (same source).
- **One slow reviewer blocks everyone.** "the entire system can be blocked while waiting for a single subagent to finish"; the lead cannot steer subagents mid-run and subagents cannot talk to each other (same source).
- **Coding is a weaker fit than research.** Work with shared context or many dependencies is "not a good fit for multi-agent systems today" (same source).
- **Duplicates and noise in the merged list.** Anthropic's Claude Code reviewer has explicit rules: "No repeats of findings already posted", "Flag the class of bug, so the author fixes every instance, not one line", and findings "only about style, diagnostics, or cleanup get dropped" ([claude.dev, How the Claude Code team does code review](https://claude.dev/blog/solving-code-review-at-anthropic/), vendor). Its docs: a verification pass discards spurious candidates, then "duplicates are collapsed and the rest are sorted by severity" ([code.claude.com/docs/en/code-review](https://code.claude.com/docs/en/code-review), secondhand).
- **Blaming the author for old problems.** Each finding is tagged "Important, Nit, or Pre-existing, so a bug the PR didn't introduce doesn't look like the author's fault" (claude.dev, vendor).
- **Severity inflation.** No study names it. Community review plugins re-check every P0/P1 against the code and "downgrade if overstated", and drop file:line citations they cannot open ([agent-review-panel](https://github.com/wan-huiyan/agent-review-panel) and similar, secondhand, blogs and READMEs only).
- **Leaking the writer's reasoning.** No direct study. Indirect: a reviewer that reads the work inside the writer's turn misses more (Self-Attribution Bias, above), and detailed reasoning persuades even when wrong (Kim and Khashabi, above).
- **Timeouts, reviewers that never return, nesting limits:** not found beyond Anthropic's "blocked while waiting for a single subagent".

## 3. Review loops: same wall, oscillation, when to stop, root cause

- **Self-correction without outside feedback makes answers worse.** "LLMs struggle to self-correct their responses without external feedback, and at times, their performance even degrades after self-correction" (Huang et al., ICLR 2024, the author's saved copy of the paper lines 23–27; [arXiv 2310.01798](https://arxiv.org/abs/2310.01798)). GPT-4 on GSM8K: 95.5 → 91.5 after round 1 → 89.0 after round 2; GPT-3.5 on CommonSenseQA: 75.8 → 38.1 (Table 3). Gains reported elsewhere come "from using oracle labels… and the improvements vanish when oracle labels are not available" (lines 67–69).
- **More debate rounds are not better than more samples.** At 9 responses, multi-agent debate scored 83.0 on GSM8K against 88.2 for plain self-consistency (Huang Table 7).
- **Reflection helps when an outside check says it failed.** Reflexion: HumanEval pass@1 91.0% against 80.1% for GPT-4 ([arXiv 2303.11366](https://arxiv.org/abs/2303.11366), secondhand); its evaluator uses test results, which Huang counts as outside feedback (Huang Table 1, "Use of oracle labels"). This is the closest research match to "write the cause, then try again".
- **Loops run away without a cap.** "One CLI PR went through more than fifty rounds of review and fixes overnight before its author stopped it." Anthropic's fix: "A round cap. After three rounds, the reviewer asks the author to step back and reconsider the approach", plus "Diff-only re-review after the first few passes", because "About 59%" of what the reviewer kept flagging "was code that had been there since the reviewer's first pass" (claude.dev, vendor).
- **The cap and filters cut rounds.** PRs needing five or more rounds: 8.9% → 1.5%; mean reviews to pass: 2.08 → 1.32; pass after one review-and-fix round: 65% → 78% (claude.dev, vendor; the post does not split which change did which).
- **Stop rules in the literature are crude.** Self-Refine stops "at a specified timestep" or on "a stopping indicator (e.g. a scalar stop score)" from the feedback ([arXiv 2303.17651](https://arxiv.org/pdf/2303.17651), secondhand).
- **A different model sees different things.** "cross-family review can catch correlated blind spots that same-family review misses" (Refute-or-Promote, abstract); the panel from "disjoint model families" shows "less intra-model bias" ([PoLL, arXiv 2404.18796](https://arxiv.org/abs/2404.18796), abstract).
- **Oscillation (fixing A breaks B):** not found as a measured failure.

## 4. What helps

| Fix | Evidence | Source |
|---|---|---|
| Several independent finders, then a separate group votes; post only what enough agree on | PRs with substantive review comments 16% → 54%; reverted share fell "by more than 40 percent" (vendor) | [claude.dev](https://claude.dev/blog/solving-code-review-at-anthropic/) |
| Review in a fresh context (a new user turn, not the writer's own turn) | monitors miss more risky or wrong actions inside an earlier assistant turn (no number on the abstract page) | [arXiv 2603.04582](https://arxiv.org/abs/2603.04582) |
| Judges from different model families | panel beats one large judge on six datasets, "over seven times less expensive", less intra-model bias | [PoLL, arXiv 2404.18796](https://arxiv.org/abs/2404.18796) |
| A run-it check before a finding is accepted (evidence before verdict) | unanimous phantom flaw killed only by a test; the gate killed about 79% of 171 candidates (83% of 30 prospectively) | [Refute-or-Promote, arXiv 2604.19049](https://arxiv.org/abs/2604.19049) |
| Checks against real behaviour, not surface checks | verifiers that only check compiling or TODOs let a broken chess program through; incorrect verification 9.10% of failures | [MAST, arXiv 2503.13657](https://arxiv.org/abs/2503.13657) |
| Round cap, then "step back and reconsider the approach" | PRs needing 5+ rounds 8.9% → 1.5%; mean rounds 2.08 → 1.32 (vendor) | [claude.dev](https://claude.dev/blog/solving-code-review-at-anthropic/) |
| Outside feedback (tests, a different checker) before reflecting | without it GPT-4 fell 95.5 → 89.0 on GSM8K in two rounds; with test feedback Reflexion reached 91.0% vs 80.1% | [Huang, arXiv 2310.01798](https://arxiv.org/abs/2310.01798); [Reflexion, arXiv 2303.11366](https://arxiv.org/abs/2303.11366) |
| Generated checklist per item | exact judge-human agreement 46.4% → 52.2% | [TICK, arXiv 2410.03608](https://arxiv.org/abs/2410.03608) |
| Yes/no instead of 3-level grades | human-judge agreement up about 20 points (secondhand) | [ResearchRubrics, arXiv 2511.07685](https://arxiv.org/pdf/2511.07685) |
| One judge call with fixed criteria, a 0.0–1.0 score and pass/fail | "the most consistent and aligned with human judgements" of the setups they tried (vendor, no number) | [Anthropic](https://www.anthropic.com/engineering/multi-agent-research-system) |
| Calibrate against people | Anthropic sorts every comment by what the author did (fixed, wrong, intentional, didn't matter) and runs the reviewer on known-clean PRs; started evals with "about 20 queries"; "manual testing remains essential" (vendor, no rates) | [claude.dev](https://claude.dev/blog/solving-code-review-at-anthropic/); [Anthropic](https://www.anthropic.com/engineering/multi-agent-research-system) |
| Swap answer order and average | proposed by Wang et al. 2024; a 2026 study found the gain small and model-dependent (secondhand) | [arXiv 2604.23178](https://arxiv.org/html/2604.23178v1) |

Counter-evidence: clarifying a rubric without human labels raised agreement between judges but not with humans ([Agreement Without Alignment, arXiv 2610.13303](https://arxiv.org/pdf/2610.13303), secondhand). Judges agreeing with each other is not proof they are right; Refute-or-Promote and the 60% correlated-error figure say the same.

## Open / not found

- A measured rate of run-to-run inconsistency for code reviewers.
- Any study of severity inflation in merged multi-reviewer findings (only community fixes).
- Any study of oscillation (fix A breaks B) in review loops.
- Any study of "stop after the same point fails twice and write the cause" as a rule; the closest are Anthropic's three-round cap (vendor) and Reflexion's written reflection after a failed test.
- Timeouts, reviewers that never return, and nesting limits: no source beyond Anthropic's blocking note.
- A direct test of leaking the writer's reasoning into the reviewer's brief.
- Claude Code Review's false-positive rate: a third-party page says under 1% (secondhand, not confirmed by Anthropic).

## Read next

- the author's agent-failures research (not shipped), C4.3 to C4.5: checks outside the worker's reach, separate reviewers, layers that fail on different cases.
- [claude.dev, How the Claude Code team does code review](https://claude.dev/blog/solving-code-review-at-anthropic/): the closest first-hand design to the plugin (finders, voters, round cap).
- Huang et al. 2023, saved at the author's saved copy of the paper: why the loop needs outside feedback.

**If something is wrong:** the source wins; fix this file and say so in the author's search log (not shipped).
