# Qwen4 Agent Intelligence Benchmark

**When More Thinking Hurts: 240 Controlled Agentic Runs of Qwen4-35B-A3B Heretic IQ3_M on a 20GB Turing GPU**

This repository publishes the completed 240-run paired agent benchmark, sanitized aggregate data, synthetic fixtures, methodology, evaluator sensitivity, and a static dashboard. The benchmark compared Q4_0 and INT8 KV cache with Low and High request-level reasoning effort on one Heretic IQ3_M checkpoint served by Strata on an NVIDIA CMP 50HX.

## Start here

- [Full report](REPORT.md)
- [Methodology](METHODOLOGY.md)
- [Limitations](LIMITATIONS.md)
- [Reproduction guide](REPRODUCE.md)
- [External baselines](EXTERNAL-BASELINES.md)
- [Interactive static dashboard](dashboard/index.html)
- Primary and supplemental scenario/tool definitions are in `benchmark/` and `benchmark/supplemental/`; 30 main and four supplemental synthetic fixtures are under `fixtures/`.
- [Machine-readable results](results/results.json)

The highest descriptive mean score was **INT8 + Low (65.58/100)**, closely followed by **Q4_0 + Low (64.44/100)**. Both High conditions scored lower and consumed substantially more reasoning tokens. Strict pass rates were low in all profiles. The study does **not** establish equivalence between KV formats or a universal effect of reasoning effort.

## What is public

Aggregated and per-run numeric outcomes, paired comparisons, evaluator sensitivity, supplemental summaries, checksummed fictional fixtures, and the portable benchmark source are included. Raw prompts, model completions, API payloads, local configuration files, credentials, weights, and production logs are excluded.

## Reuse and licenses

The S11–S14 arithmetic, epistemic, and memory-safety definitions are included under `benchmark/supplemental/`; four 30K supplemental fixtures are checksummed in `fixtures/supplemental/manifest.json`.

Original benchmark software is MIT-licensed. Documentation and synthetic fixtures are CC BY 4.0. Third-party model and engine artifacts are not included; see their upstream licenses and [limitations](LIMITATIONS.md).
