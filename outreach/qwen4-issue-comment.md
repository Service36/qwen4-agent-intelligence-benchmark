We ran a separate 240-run Russian-language agent benchmark on a single pinned Heretic IQ3_M checkpoint using Strata, with Q4_0/INT8 KV and Low/High reasoning effort. Our Unicode/lexicon heuristic flags in the final-answer channel were limited to repeated-phrase patterns; it flagged no Han characters or mixed-script words in these runs. This is not evidence that language leakage is absent: the detector is heuristic, our task distribution differs from this issue, and we did not test stock BF16 on this agent harness.

Public report and aggregate data: https://github.com/Service36/qwen4-agent-intelligence-benchmark

The benchmark's language findings and limitations are documented separately; we are sharing this as a related measurement, not as a reproduction of the German/RAG result in this issue.
