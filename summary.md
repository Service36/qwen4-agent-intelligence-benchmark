# Summary

The strongest descriptive profile was INT8 + Low: mean raw score 65.58/100, 23/60 successful completions, 16/60 strict passes. Q4_0 + Low scored 64.44/100, with 21/60 successful completions and 13/60 strict passes. Strict rates were low across all four conditions.

| KV | Effort | Score | Strict pass | Successful completion | Mean reasoning tokens |
|---|---|---:|---:|---:|---:|
| INT8 | low | 65.58 | 16/60 (26.7%) | 23/60 (38.3%) | 379.6 |
| INT8 | high | 50.56 | 0/60 (0.0%) | 1/60 (1.7%) | 844.1 |
| Q4_0 | low | 64.44 | 13/60 (21.7%) | 21/60 (35.0%) | 310.0 |
| Q4_0 | high | 52.63 | 3/60 (5.0%) | 4/60 (6.7%) | 673.2 |

High effort used about 2.2× as many reasoning tokens on average as Low while producing fewer successful completions. This is an observed outcome/cost relationship in this test, not a causal explanation of model cognition.

Paired score differences (scenario-cluster bootstrap, n=60) were:

- INT8 low minus INT8 high: +15.02 points (29.711% relative), 95% CI [+0.96, +28.85], W/L/T 35/15/10.
- Q4_0 low minus Q4_0 high: +11.82 points (22.457% relative), 95% CI [-0.78, +24.68], W/L/T 33/23/4.
- INT8 minus Q4_0 at low: +1.14 points (1.771% relative), 95% CI [-4.08, +6.15], W/L/T 21/20/19.
- INT8 minus Q4_0 at high: -2.06 points (-3.921% relative), 95% CI [-7.50, +2.73], W/L/T 17/21/22.
- KV × effort interaction: (INT8 Low−High) − (Q4_0 Low−High): +3.20 points (n/a% relative), 95% CI [-3.73, +10.66], W/L/T 27/26/7.

The KV confidence intervals include zero; they do not prove equivalence. The benchmark used one pinned Heretic IQ3_M model, a single Strata build, and a non-native tool-history workaround. Stock BF16 was not tested. See [REPORT.md](REPORT.md) and [LIMITATIONS.md](LIMITATIONS.md).
