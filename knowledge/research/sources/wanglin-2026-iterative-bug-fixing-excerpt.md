# Excerpt: "If It's Not Buggy, Don't Fix It: On the Dynamics of Iterative Bug-fixing with LLMs" (Wang-Lin, Isopoussu, Mahon, 2026)

**Source:** https://arxiv.org/html/2609.10123v1 · fetched 2026-12-02 · arXiv preprint, licence as shown on the arXiv page (not checked); short quotes for research, with credit

Setup: Gemini 2.5 Flash-Lite and Qwen2.5-7B-Instruct; 20 CodeContests+ problems × 40 C++ submissions; up to 100 turns; no history between steps; whole-file edits or search/replace blocks (SRBs).

> "the rate of repair of buggy programs is less than that of the damage to correct programs"

> "LLMs are overeager to find (pseudo-)bugs, causing correct programs to fail"

> "the same changes are added and removed again ad infinitum"

> "SRBs induce significantly more cycles than whole-edits"

> For SRBs, "the damage rate is substantially higher than the repair rate"; for whole-file edits, "the two are similar."

Repair α / damage β, starting from correct code, τ=0: Gemini SRB 0.062 / 0.293; Gemini whole-file 0.040 / 0.165; Qwen SRB 0.041 / 0.424; Qwen whole-file 0.016 / 0.099. Chains were stopped when a state repeated.
