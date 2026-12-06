# External baselines and related work

Sources were reviewed on 2026-12-06. Results below have different prompts, hardware, sampling, weights, or evaluators and must not be treated as direct baselines for this agent study.

## Heretic author evaluations

The current [Heretic GGUF model card](https://huggingface.co/synthetic0x/Qwen4-35B-A3B-Heretic-GGUF) publishes several distinct evaluations:

- **Stock BF16 vs Heretic V1 BF16 downstream tasks:** temperature 0, non-thinking mode for HumanEval, LiveCodeBench v6, GPQA, and MMLU-Pro. Reported values include HumanEval 151/164 vs 152/164, LiveCodeBench 23/60 vs 22/60, GPQA subset 59/100 vs 50/100, and MMLU-Pro 86/140 vs 88/140. These are not tool-using agent tasks and should not be merged with our scores.
- **Stock BF16 to Heretic BF16 distribution shift:** author reports WikiText-2 perplexity 7.3929 vs 7.3622, mean KL divergence 0.0408 ± 0.0015, and same top-1 token agreement 92.41%, measured on 2×A40 with 20×512 tokens.
- **Heretic BF16 vs quantized artifacts:** the card reports separate WikiText-2 and cross-domain perplexity/KLD/top-1 metrics. For IQ3_M it reports WikiText-2 PPL 7.8056 (Δ +0.4275), KLD 0.1814, top-1 82.22%; cross-domain KLD 0.1349, top-1 91.45%, PPL 2.4992. The card reports SMX3_XL V2 cross-domain KLD 0.0909, top-1 92.84%, PPL 2.4085. These are token-level distribution/quality measures, not agent reliability, and the current card includes V2 material after the pinned checkpoint used here.
- **V2 optional LoRA:** current model-card material describes an optional 1.30 MiB dense-only LoRA and separate multi-language/effort tests. The campaign here used pinned revision `5bd4734cdc2c3b2f36fda032ee7138e1d7bf42ea` and applied no LoRA. Do not attribute the current V2 tables to our tested artifact.

## Qwen language-leakage issue

[Qwen4 issue #15](https://github.com/QwenLM/Qwen4/issues/15), opened 2026-12-04, reports mixed-language fragments in German answers across multiple runtimes and quantizations, with a separate BF16 report linked by the author. That is independent evidence of related Qwen-family behavior, not a stock-vs-Heretic reproduction of our Russian agent setup. Our own Unicode heuristics flagged repeated phrases but no Han or mixed-script tokens; the detector was not ground truth. [Our related measurement comment](https://github.com/QwenLM/Qwen4/issues/15#issuecomment-7460019732) is not a reproduction of the German/RAG result.

## Strata tool-call parser issue

[Strata issue #8057](https://github.com/Niko1221/Strata/issues/8057) reports inline Qwen4 tool calls inside thinking being dropped. [PR #8073](https://github.com/Niko1221/Strata/pull/8073) was open on 2026-12-06 and proposes parser recovery. This parser behavior is separate from the benchmark's Jinja tool-history replay workaround. It should not be conflated with scored task failures unless a request trace establishes a dropped call. A sanitized parser-only example is in [`examples/strata_inline_tool_call_parser.py`](examples/strata_inline_tool_call_parser.py); it uses `fixture://` identifiers and never executes tools. [Our separate local audit note](https://github.com/Niko1221/Strata/issues/8057#issuecomment-7460020992) reports a parser-source reproduction and distinguishes it from the harness serialization workaround.

## Other independent references

- [Qwen4-35B-A3B model card](https://huggingface.co/Qwen/Qwen4-35B-A3B), official checkpoint and architecture documentation.
- [QwenLM/Qwen4 source repository](https://github.com/QwenLM/Qwen4).
- [Strata source repository](https://github.com/Niko1221/Strata).
- [Classmethod Qwen4 effort survey](https://dev.classmethod.jp/en/articles/dgx-spark-qwen4-35b-a3b-first-touch/): a separate DGX Spark local study with a different task set, language, runtime, and repetition design.
- [Qwen4-35B-A3B benchmark repository](https://github.com/lifeidle/Qwen4-35B-A3B-Benchmarks/blob/main/BENCHMARKS.en.md): varied configurations and benchmarks; not matched to our agent harness.
- [When More Thinking Hurts (Findings of ACL 2026)](https://aclanthology.org/2026.findings-acl.1199/) and [Does Thinking More Always Help? (NeurIPS 2025)](https://papers.neurips.cc/paper_files/paper/2025/file/fc067ac218430c409d6f65403328f740-Paper-Conference.pdf) provide broader prior work on reasoning-effort trade-offs. They do not evaluate this exact model/runtime.

No external stock BF16 run used this exact synthetic agent benchmark and Strata setup. A direct claim of Q4_0/INT8 or Low/High equivalence is not supported by these sources.
