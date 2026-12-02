# Excerpt: "Cross-Context Review: Improving LLM Output Quality by Separating Production and Review Sessions" (Tae-Eun Song, 2026)

**Source:** https://arxiv.org/abs/2603.12123 · fetched 2026-12-02 · arXiv preprint, licence as shown on the arXiv page (not checked); abstract only

30 artifacts with 150 injected errors; four conditions: same-session self-review (SR), repeated self-review (SR2), context-aware subagent review (SA), cross-context review in "a fresh session with no access to the production conversation history" (CCR).

CCR F1 28.6% against SR2 21.7% (paired t, p < 0.001; Holm-adjusted p = 0.004 over three runs). SA 23.8% (p = 0.057) and SR 27.1% (p = 0.26), not significant.

> "The central result is that a second review helps only when it happens in a fresh session."

> "CCR needs no infrastructure and costs one extra session."

v2 note: "the first version's advantages over these two baselines came from run 1."
