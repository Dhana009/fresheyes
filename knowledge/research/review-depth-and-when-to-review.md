# Review depth, and how an agent knows it is reviewing

**For:** whoever designs fresheyes v0.2 (any review, by default, for agents)
**What:** a short look at review levels (light, medium, strong), what picks the level, and how a review gets started
**Why:** The author, 2026-12-03: "you can have light, medium, strong… some tasks don't need that much… the agent can pick… or
confirm with the user"; "when the agent is supposed to review some work… this becomes the default system".

This was a short search . Pages were read through one fetch helper; nothing
was saved under `sources/`. Vendor posts are marked as such.

## 1. Depth should follow risk, not size

* Qodo (vendor, own repos) runs four levels: Fast ("A single pass on a light model"), Balanced ("One complete pass on the
  benchmark-leader model. The default."), Deep ("Several passes across different models"), and Auto, which also skips
  generated files, lockfiles and pure formatting. Size was the wrong signal: "size is rarely what determines whether a
  review is hard"; a "thousand-line mechanical rename frequently went to Deep". What helped: how spread out the change is
  (hunk count), with blast radius and uncertainty. "Uncertainty should produce a more capable review, not a lighter one."
  Auto matched Balanced's F1 while cutting model cost 21%, tokens 30% and runtime 27%.
* Pyor (vendor, opinion with one citation): tiers 0 to 3, picked by blast radius, "longevity (throwaway or
  load-bearing), and ownership (solo or shared)"; "A change scores high on any one of these and the rigor should rise."
  Some areas always get the top tier ("auth, payments, user data, or migrations"). "anyone can bump a PR up a tier on
  suspicion, and nobody can bump one down without the owner." "a tier that depends on per-PR judgment collapses back
  into one process under pressure."
* IEEE 1028 (via Wikipedia and IEEE pages): reviews run along a scale of formality, from buddy checks to walkthroughs,
  technical reviews and inspections; the standard does not say how to choose one.
* Porter et al. and the CACM column (older inspection studies): changing the process structure barely changed how many
  defects were found, but it changed the cost a lot; review meetings added about 8%.

## 2. A separate checker beats checking yourself

* "Rethinking Verification in Agent Harnesses" (arXiv 2610.34577, 17 designs, 7 coding models): the agent rechecking
  itself cost 1.48 to 1.76 times baseline for small gains (−0.5 to +6.2 points); a separate critic in a fresh context
  gained 5.9 to 9.5 points (Terminal-Bench) and 3.9 to 6.6 (SWE-bench) at 1.00 to 1.25 times the cost. Given only the
  task and the changes, it did nearly as well as when it also saw the trajectory. More critics or rounds added up to 3.5
  points more. "The critic does not have permission to modify the deliverable." This matches the bank page
  `reviewing-work/fresh-reviewers.md`.

## 3. How a review gets started

* Anthropic, "Building verification loops in Claude Code with skills" (2026-07-22): checks run because they are invoked
  or because a skill calls them; the agent judging on its own when to verify is not described. Standalone checks suit
  "cross-cutting checks that don't apply every time"; "you've outgrown standalone… when you're running it after every
  change". The named failure: "the skill's description or earlier instructions aren't pulling the appended check in."
* Nobody found here detects "this is a review" from the agent's own words. The closest is Qodo's router (a small
  classifier plus fixed rules) choosing the depth once a review is already happening.
* Our own measurement (2026-09-09): a skill description reached 0 of 3 agents, a rule in CLAUDE.md 3 of 3.

## What this means for fresheyes v0.2

1. Three levels, light, medium and strong, picked by risk (how far a mistake would spread, how long the work lives,
   who else relies on it) and by uncertainty, not by size. Uncertain means one level up, never down.
2. Fixed rules beat judgment under pressure: the person can mark kinds of work as always strong. The agent may raise the
   level on its own; lowering it below a rule needs the person.
3. Keep the reviewer fresh, read-only, given the task and the work only.
4. Starting needs more than a skill: a short guide in the agent's instructions, plus a nudge at the moment a subagent
   starts. Neither blocks.
