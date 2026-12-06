# Methodology

## Design

The primary matrix has 10 fictional deterministic scenarios (S01–S10), three initial serialized prompt targets (8,000 / 30,000 / 60,000 tokens), two seeds (42, 123), two KV formats (Q4_0 / INT8), and two request-level reasoning efforts (Low / High): 240 completed runs, 60 per KV/effort condition. Each scenario/context fixture is identical across effort, KV, and seed conditions. Fixture JSON files and content hashes are included.

Sampling was temperature 0, top_p 1.0, with the same seed across paired cases. Each model reply could call only the benchmark's virtual tools. A client agent loop sent tool results back and continued until completion or a fixed step/token limit. The evaluator was deterministic and rule based; it never asked another model to grade the output.

## Scoring

The primary score weights are task success 40%, constraint compliance 25%, self-correction 15%, factual accuracy 15%, and action economy 5%. A dimension that does not apply to a scenario is removed and remaining weights are normalized. The exact implemented rule is `benchmark/scoring.py`. Strict pass requires successful completion, no evaluator critical flag, and no deterministic hallucination flag. Successful completion is reported separately.

Primary scores are preserved as originally calculated. Two supplemental evaluator reviews remain separate:

1. S08 sensitivity removes 11 likely false-positive forbidden-file critical flags only when the file was changed via the permitted component-upgrade tool. Classification and task success are unchanged.
2. S12 arithmetic review clears four false-positive substring/negation flags. It does not alter primary scores.

## Statistical comparisons

Every primary contrast is paired by scenario, context target, and seed. The pooled primary contrast has 60 pairs. Confidence intervals resample the ten scenario-level means with replacement (20,000 percentile bootstrap replicates; deterministic seed 20261206). Context-specific comparisons have 20 paired runs, represented by ten scenario means with two seed repeats. Win/loss/tie counts refer to individual paired score differences. A confidence interval crossing zero is not evidence of equivalence.

## Context sizing

Fixtures were token-counted with the Qwen tokenizer and original chat template, including system prompt, tool schemas, and fixture history. Actual context usage can grow during the agent loop. The principal suite begins at 8K, 30K, or 60K tokens; 60K is not a session-wide maximum. All primary fixtures fit inside both active runtime windows.

## Runtime conditions

Both KV profiles used the same Strata binary SHA-256, model file, tokenizer, MTP2 IQ4_NL, prefill 4096, KV resident 4096, conversation cache 8192 MiB/four slots, vision disabled for text tasks, and request sampling. Q4_0 was configured for 1,048,576 context; INT8 for 131,072. The tested contexts were all at or below 60K. Context limits are a profile-level difference and matter when interpreting any extrapolation beyond the evaluated lengths.

## Tool history protocol

API tool calls in model responses were genuine structured tool calls and executed only in the virtual environment. For a subsequent request, the harness did not replay the prior assistant `tool_calls`/tool messages natively: the installed Qwen Jinja template used an `items` filter unavailable in the benchmark's system-Python Jinja environment. The harness therefore represented calls as an assistant text ledger and observations as a harness-owned user message. This can change the learned conversational format and is a key external-validity limitation. It is a benchmark environment compatibility issue, not evidence that the Strata production Jinja environment lacked the filter.

The reasoning policy retained returned `reasoning_content` in subsequent assistant history. The primary campaign did not change this policy. The supplemental include/strip test was client-side; the adapter did not support a verified server-side `preserve_thinking` request-kwarg A/B.

## Supplemental suite

S11–S14 each had a small selected-case pilot at 30K, seed 42, for the four KV/effort combinations; results are descriptive. Four additional reasoning-history pairs were run. These are stored separately and do not increase the primary n=240 or alter its scores. Optional 100K/150K checks were not run.

## Telemetry

Prompt/completion/reasoning usage and engine timings were included only when present in saved Strata response records. Client TTFT and wall time are labeled as client measurements. Unmatched `/metrics` rows are not guessed; KV host reads are unavailable when a unique request correlation could not be established. Public telemetry is aggregated and contains no raw messages or tool arguments.
