# Reproduce the benchmark

This package provides the synthetic scenarios, checksummed initial contexts, deterministic evaluator, isolated virtual tools, Strata client, tokenizer adapter, and a single-case runner. Reproducing model outputs requires a compatible Strata server and the exact tokenizer/template assets; weights are not included or downloaded by this repository.

## Requirements

- Python 3.10+ and PyYAML available in the chosen environment.
- A running OpenAI-compatible Strata server. The published run used model alias `qwen4`.
- The tested or a documented substitute Qwen tokenizer and chat template.
- A local API key supplied only through the process environment.

Set the paths for your own environment (do not put credentials in command history or source files):

```bash
export STRATA_API_BASE_URL=http://127.0.0.1:8081
export STRATA_API_KEY='provided by your local operator'
export STRATA_MODEL_ALIAS=qwen4
export STRATA_TERMINAL_SOURCE=/path/to/Strata/terminal
export QWEN_TOKENIZER_DIR=/path/to/tokenizer/assets
```

The tokenizer directory must provide `tokenizer.json`, `vocab.json`, `merges.txt`, `token_type.json`, and `chat_template.jinja`. The Strata source directory must expose the compatible `serve.frontend` and `strata_tokenizer` modules. Compare every asset hash with [the published manifest](manifests/manifest.json) before claiming exact reproduction.

## Verify fixtures

From the repository root:

```bash
sha256sum -c SHA256SUMS
```

The canonical per-fixture hashes are in `fixtures/manifest.json`. Do not modify fixture content between paired runs.

## Run offline deterministic checks

The virtual tools, arithmetic oracles, and supplemental safety rules can be checked without contacting Strata:

```bash
python3 -m benchmark.offline_checks
python3 -m benchmark.supplemental.offline_checks
```

Both should report `passed: true`; they do not call the model or use host-side commands on model output.

## Run one case

Example for one Q4_0 Low case (only the supplied virtual tools are available to the model):

```bash
python3 -m benchmark.run_case \
  --fixture fixtures/S02/30k.json \
  --kv q4_0 --effort low --seed 42 \
  --profile-max-context 1048576 \
  --output local-results/S02-q4-low-30k-42.json
```

Use the same fixture, seed, sampling settings, and profile identity for paired comparisons. INT8 reproduction should pass its actual active maximum context (131072 for the published profile). The runner writes its complete local output, including model text and request traces, to the specified output path. Keep that file private; the public repository intentionally contains only sanitized aggregates.

## Full matrix

The original orchestration/resume manager was tied to a private host lifecycle and has not been published. To run a full matrix, orchestrate `benchmark/run_case.py` externally and enforce one inference server, exclusive benchmark load, active-profile verification, resume keys, and atomic output writes. Do not run a second model instance on constrained hardware. Full exact reproduction also requires the pinned model artifact, matching Strata build, tokenizer, and a compatible server-side template.

## Deterministic evaluator only

The scoring code can be imported without contacting the model. The primary scores in `results/results.json` are the saved campaign values; this package does not silently re-score or replace them. The S08/S12 alternate analyses are published separately.
