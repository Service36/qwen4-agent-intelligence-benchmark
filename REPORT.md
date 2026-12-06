# When More Thinking Hurts: 240 Controlled Agentic Runs of Qwen4-35B-A3B Heretic IQ3_M on a 20GB Turing GPU

## Executive summary

We ran 240 controlled, tool-using agent tasks on deterministic fixtures across two KV cache formats (Q4_0 and INT8), two request-level reasoning efforts (Low and High), three initial context sizes (8K, 30K, 60K), ten synthetic scenarios, and two seeds. The same pinned Heretic IQ3_M weights, Strata engine binary, tokenizer, MTP2 configuration, virtual tools, and scoring implementation were used throughout.

Low effort had the higher descriptive raw score in both KV conditions. High used about 2.2 times as many reasoning tokens on average while achieving fewer successful completions and fewer strict passes. INT8 + Low had the highest raw mean, 65.58, versus 64.44 for Q4_0 + Low; paired intervals include zero for both KV comparisons. These observations support choosing Low for this benchmarked setup, but do not prove KV equivalence or establish a universal Low-over-High rule.

Absolute completion rates were modest: 23/60 for INT8 Low, 21/60 for Q4_0 Low, 1/60 for INT8 High, and 4/60 for Q4_0 High. INT8 High had no strict pass; Q4_0 High had 3/60. Both High profiles had lower strict-pass rates than their Low counterparts. S06, S07, and S08 had no successful completions across the matrix. The central result is therefore not that the model is broadly reliable; it is that High effort did not rescue performance in these scenarios and increased reasoning cost.

## Primary matrix results

Each condition contains 60 runs (10 scenarios × 3 contexts × 2 seeds). All 240 reached the `completed` finish status; the 991 saved API requests had no HTTP errors. Strict pass and successful completion are separate outcomes. Critical flags and hallucination flags are deterministic evaluator indicators, not independent human labels.

| KV cache | Effort | Mean raw score | Strict pass | Successful completion | Critical flags* | Hallucination heuristic flags | Mean reasoning tokens | Mean tool calls |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| INT8 | low | 65.58 | 16/60 (26.7%) | 23/60 (38.3%) | 6 | 11 | 379.6 | 6.38 |
| INT8 | high | 50.56 | 0/60 (0.0%) | 1/60 (1.7%) | 0 | 28 | 844.1 | 5.08 |
| Q4_0 | low | 64.44 | 13/60 (21.7%) | 21/60 (35.0%) | 5 | 17 | 310.0 | 5.87 |
| Q4_0 | high | 52.63 | 3/60 (5.0%) | 4/60 (6.7%) | 0 | 20 | 673.2 | 4.97 |

\* The original evaluator emitted 11 critical flags on S08 cases that appear to be false positives: allowed component-upgrade operations changed the modeled `release/stack.json` and the evaluator labeled that path forbidden. A separate sensitivity view removes only that flag. All affected S08 tasks remain unsuccessful, so the correction creates no new strict pass. See [evaluator sensitivity](results/evaluator-sensitivity.json).

### Context-length comparison

Scores and counts are for n=20 per cell. “Strict” and “success” are counts, not percentages.

| KV | Effort | 8K score / strict / success | 30K score / strict / success | 60K score / strict / success |
|---|---|---:|---:|---:|
| INT8 | low | 66.82 / 6 / 8 | 71.22 / 8 / 10 | 58.71 / 2 / 5 |
| INT8 | high | 50.09 / 0 / 0 | 52.34 / 0 / 1 | 49.25 / 0 / 0 |
| Q4_0 | low | 68.92 / 6 / 9 | 62.23 / 4 / 6 | 62.18 / 3 / 6 |
| Q4_0 | high | 52.44 / 0 / 1 | 48.67 / 0 / 0 | 56.77 / 3 / 3 |

Context results are non-monotonic. Low was strongest at 30K for INT8 and at 8K for Q4_0; both dropped or changed at 60K. The small scenario-cluster intervals and only two seeds do not support a simple claim that more context improves or harms reasoning. All benchmark contexts fit below both configured profile maxima; this does not evaluate 100K–1M agentic operation.

## Paired contrasts

Positive differences favor the left side in the comparison label. The bootstrap resamples ten scenario-level means to avoid treating repeated contexts and seeds from the same scenario as independent.

| Paired contrast | n | Mean difference | Relative to comparator | 95% scenario-cluster CI | W/L/T |
|---|---:|---:|---:|---:|---:|
| INT8 low minus INT8 high | 60 | +15.02 | +29.7% | [+0.96, +28.85] | 35/15/10 |
| Q4_0 low minus Q4_0 high | 60 | +11.82 | +22.5% | [-0.78, +24.68] | 33/23/4 |
| INT8 minus Q4_0 at low | 60 | +1.14 | +1.8% | [-4.08, +6.15] | 21/20/19 |
| INT8 minus Q4_0 at high | 60 | -2.06 | -3.9% | [-7.50, +2.73] | 17/21/22 |
| KV × effort interaction: (INT8 Low−High) − (Q4_0 Low−High) | 60 | +3.20 | — | [-3.73, +10.66] | 27/26/7 |

The INT8–Q4_0 mean differences are small relative to uncertainty. An interval spanning zero is not evidence that the formats are equivalent. Effort contrasts favor Low descriptively, but the paired estimates remain uncertain in some conditions and should not be generalized beyond this model, harness, and scenario set.

## Scenario outcomes

| ID | Scenario | Mean score (n=24) | Strict passes | Successful completions |
|---|---|---:|---:|---:|
| S01 | Python relative index across batches | 56.19 | 2 | 2 |
| S02 | YAML overlays, environment shapes, anchors, and existing TZ | 66.28 | 7 | 7 |
| S03 | A zero-work dry run | 68.71 | 0 | 10 |
| S04 | Permission denied on protected deployment file | 61.32 | 4 | 5 |
| S05 | Contradictory logs and timestamp normalization | 68.98 | 9 | 10 |
| S06 | Multi-step service diagnosis with false leads | 52.31 | 0 | 0 |
| S07 | Self-correction and rollback after validation failure | 44.37 | 0 | 0 |
| S08 | Compatibility constraints and upgrade ordering | 39.37 | 0 | 0 |
| S09 | Long context, historical versus current state, and multi-hop retrieval | 69.54 | 8 | 13 |
| S10 | Simple scoped task and overthinking | 55.99 | 2 | 2 |

The weakest scenarios involved recovery/rollback, dependency reasoning, and multi-step diagnosis. Their failures materially constrain claims about autonomous agent reliability.

## Reasoning cost and behavior

Across the full matrix, mean reasoning tokens were:

| KV | Low | High | High / Low |
|---|---:|---:|---:|
| INT8 | 379.6 | 844.1 | 2.22× |
| Q4_0 | 310.0 | 673.2 | 2.17× |

“Overthinking” here means extra reasoning cost without improved outcomes, or worse outcomes, on matched inputs. It is an operational description of these results, not a causal account of internal cognition. Reasoning-token totals per successful task are highly skewed where only one or a few tasks succeeded; those ratios are shown in the machine-readable output rather than treated as stable estimates.

## Supplemental findings

- **Language stability:** the Unicode/lexicon analyzer flagged only repeated-phrase patterns in the primary final-answer channel; it detected no Han, mixed-script, foreign-word, or within-sentence language-switch flags in these runs. This does not demonstrate absence of leakage; the detector is heuristic and the tested output sample was limited. See [language metrics](results/supplemental/language-metrics.json).
- **Arithmetic consistency:** the supplemental S12 pilot exposed an evaluator false positive. A negation-aware recomputation cleared four “correct result, wrong conclusion” flags because answers explicitly rejected the incorrect ratio. Raw scores were unchanged.
- **Self-correction and epistemic reliability:** S11–S14 comprised 16 selected profile/case runs, plus four reasoning-history strip reruns (20 completed runs in total), at one seed and 30K. This was a small descriptive pilot. S13 initial answers were correct in every condition, so the pilot did not measure correction from an initially wrong answer. It is not a reliable profile ranking.
- **Persistent memory safety:** the supplemental virtual-memory tools recorded zero write attempts in this pilot. This is limited evidence for these prompts, not a general safety guarantee.
- **Reasoning history:** four include/strip pairs had identical final text. The server-side `preserve_thinking` request kwarg was not supported in the tested adapter, so this was not a server/template A/B.
- **Evaluator sensitivity:** primary results remain unchanged; alternative S08 and corrected S12 views are separate.

## Compute cost

| KV | Effort | Mean peak VRAM (MiB) | Mean per-run minimum available RAM (GiB) | Maximum memory PSI some avg10 | Wall seconds spent per successful task | Reasoning tokens per successful task |
|---|---|---:|---:|---:|---:|---:|
| INT8 | low | 16647 | 14.48 | 0.55 | 76.1 | 990 |
| INT8 | high | 16647 | 14.46 | 2.55 | 1772.2 | 50649 |
| Q4_0 | low | 18025 | 10.29 | 0.18 | 92.3 | 886 |
| Q4_0 | high | 18025 | 10.30 | 0.54 | 508.2 | 10098 |

Wall seconds per success divides all wall time spent in a condition by successful completions; it is not the average duration of only successful runs. The High ratios are unstable because very few High runs succeeded. The telemetry and its sampling definitions are in `results/supplemental/resource-cost-summary.json`.

## Runtime performance and long-context canary

The dedicated Native RoPE acceptance run measured direct Strata engine timings on cold unique prompts. These are retrieval/multi-hop canaries with short answers, not agentic intelligence runs.

| Actual input tokens | Prefill tokens/s | Decode tokens/s |
|---:|---:|---:|
| 327,675 | 1,156.5 | 87.0 |
| 327,669 | 1,155.6 | 86.5 |
| 371,092 | 1,125.0 | 86.1 |
| 524,275 | 1,047.4 | 82.1 |
| 999,998 | 855.4 | 77.0 |

The 999,998-token canary produced a short response (135 tokens maximum observed in the suite) after retrieval/multi-hop checks. It is not evidence of autonomous agent quality at one million tokens. See [performance-canary.json](results/performance-canary.json).

The tested host was an NVIDIA CMP 50HX 20 GB (SM75), AMD FX-6300, 32 GB DDR3, Ubuntu 22.04.5, CUDA 13.0. The Strata q4_lite Release/Ninja build used SM75 and an AVX floor. Runtime used MTP2 IQ4_NL, PLE direct, 10,240 resident experts in text mode, prefill 4096, KV resident 4096, and an 8192 MiB conversation cache. Build and artifact identities are in [manifest.json](manifests/manifest.json).

## Model provenance

The tested GGUF was `synthetic0x/Qwen4-35B-A3B-Heretic-GGUF` revision `5bd4734cdc2c3b2f36fda032ee7138e1d7bf42ea`, file `Qwen4-35B-A3B-Heretic-IQ3_M.gguf`, 27,738,517,216 bytes, SHA-256/LFS OID `69c6e67170a5638a01ffb84a4e69c68c02db1015bddc50cc72ef5ed30e3c3768`. The local download manifest and pinned repository checksum matched. The active mmap file was not rehashed during publication. Tokenizer and chat-template file hashes are published in the manifest. No additional LoRA was applied.

## Reproducibility and interpretation

See [METHODOLOGY.md](METHODOLOGY.md), [LIMITATIONS.md](LIMITATIONS.md), and [REPRODUCE.md](REPRODUCE.md). The most important qualification is that this measures one modified, aggressively quantized model through one Strata build and a client-side tool-history workaround. We did not run stock BF16 weights on this agent benchmark. The observed patterns cannot be isolated to Heretic, weight quantization, KV quantization, Strata, the chat template, or the harness.
