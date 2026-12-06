# Qwen4-35B-A3B Heretic: controlled agentic comparison of Low/High effort and Q4_0/INT8 KV

We completed a controlled 240-run agent benchmark of the pinned `Qwen4-35B-A3B-Heretic-IQ3_M.gguf` artifact on Strata and an NVIDIA CMP 50HX 20 GB (SM75). The benchmark compares Q4_0 vs INT8 KV and request-level Low vs High reasoning effort over 10 deterministic synthetic tool-use scenarios, three initial context sizes (8K/30K/60K), and two seeds.

Repository and complete report: https://github.com/Service36/qwen4-agent-intelligence-benchmark

Descriptively, Low scored higher than High in both KV profiles. INT8+Low had the highest raw mean (65.58/100) and Q4_0+Low scored 64.44/100. Strict pass rates were 26.7%, 21.7%, 5.0%, and 0% for INT8 Low, Q4_0 Low, Q4_0 High, and INT8 High, respectively. High used about 2.2× as many reasoning tokens as Low but had fewer successful completions in these scenarios. The absolute success rates were modest, and the paired KV intervals include zero; we do not claim equivalence or causal attribution.

The model file is pinned to revision `5bd4734cdc2c3b2f36fda032ee7138e1d7bf42ea`, SHA-256 `69c6e67170a5638a01ffb84a4e69c68c02db1015bddc50cc72ef5ed30e3c3768`. No additional LoRA was applied. Stock BF16 weights were not run on this agent benchmark. The repository documents runtime and evaluator limitations, including the tool-history representation workaround and the separate S08/S12 evaluator corrections.

We would be grateful for feedback and, if useful, a link from the model's Community Benchmarks section. Questions for the authors:

1. Have similar High-effort reasoning failures been observed on stock BF16?
2. Are there stock-vs-Heretic multi-step agentic results?
3. Have language anomalies been observed to vary with reasoning effort?
4. Is there a comparison of IQ3_M and SMX3_XL on tool-using tasks?
5. Would you be interested in reproducing this benchmark on stock BF16 and Heretic BF16?

We are not claiming the observed patterns reproduce on the stock model. The fixtures and score data are public; raw completions and API traces are withheld, and the methodology explains the resulting audit limits.
