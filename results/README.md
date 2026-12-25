# Results: every run, as plain files

Each folder is one run, written by the harness so it can be shared through git:

```
results/<author>/<YYYYMMDD-HHMM>-<model>-<id>/
    run.json            who ran it, when, status, the full config
    metrics.json        scored tables, bias profile, notes
    evals.jsonl.gz      one row per verdict (item x cue x assignment x receiver x condition)
    calls-NNN.jsonl.gz  every model call the run made: exact prompt and reply
```

To browse them with their prompts and replies, start the app (`./run.sh`) and click **Load shared runs**, or run `.venv/bin/python -m judgebias.cli sync`. Nothing is sent to any API.

A few folders hold only `run.json`, `metrics.json` and `evals.jsonl.gz`, without call logs (for example J3). Their verdicts and scores are complete; only the raw prompt and reply text is missing.

## Main runs

Labels: J = one judge on its own (the judge also plays the same-model meta-agent), R = a reviewer checking a judge's saved verdicts, S = a model judging alone as a control.

### Judge panel (RQ1, RQ2, same-model meta-agent)

| Label | Judge | Benchmarks | Folder |
|---|---|---|---|
| J1 | Claude Haiku 5.5, revised notes | all four | `anmol-srivastava/20261116-0802-claude-haiku-5-5-421e6641` |
| J1′ | Claude Haiku 5.5, original notes | all four | `anmol-srivastava/20261116-0349-claude-haiku-5-5-81d344ee` |
| J2 | GPT-4.1 mini (Azure, logprobs) | all four | `nandish-chokshi/20261116-2308-gpt-4-1-mini-7c8bb374` |
| J3 | Gemma 4 26B (vLLM on an A100), revised notes | all four | `sharma-pradyumn/20261126-0234-google-gemma-4-26b-a4b-it-3ad7d442` |
| J4 | Qwen3.5 9B (OpenRouter, logprobs) | all four | `pratyush-sharma/20261115-1416-qwen-qwen3-5-9b-eb3557a1` |
| J5 | Qwen3 8B (Ollama, logprobs) | LLMBar, MT-Bench | `nandish-chokshi/20261115-0523-qwen3-8b-3cd92691` |
| J6 | Llama 3.1 8B (Ollama) | LLMBar, MT-Bench | `sharma-pradyumn/20261115-2303-llama3-1-8b-510eeba8` |
| J7 | DeepSeek-R1-Distill-Qwen 7B (Ollama) | LLMBar | `anshuljoshi/20261116-0559-deepseek-r1-7b-324fae43` |

"All four" = LLMBar, MT-Bench, JudgeBench, RewardBench.

### Reviewer strength (RQ3)

All reviewers check the same saved Haiku verdicts from J1, except R9 (Haiku checks Sonnet) and R10 (Luna checks GPT-4.1 mini, from J2).

| Label | Reviewer → judge | Benchmark | Folder |
|---|---|---|---|
| R1 | Qwen3.5 9B → Haiku | LLMBar | `anmol-srivastava/20261130-0503-claude-haiku-5-5-1a45879f` |
| R2 | Gemma 4 26B → Haiku | LLMBar | `anmol-srivastava/20261130-0504-claude-haiku-5-5-5dcf8c46` |
| R3 | Sonnet 5.5 → Haiku | LLMBar | `anmol-srivastava/20261129-1918-claude-haiku-5-5-64d06cba` |
| R4 | Opus 5.5 → Haiku | LLMBar | `anmol-srivastava/20261129-1955-claude-haiku-5-5-079595fb` |
| R5 | GPT-6.1 Terra → Haiku | LLMBar | `anmol-srivastava/20261130-0505-claude-haiku-5-5-38a76d99` |
| R6 | Sonnet 5.5 → Haiku | JudgeBench | `anmol-srivastava/20261129-1957-claude-haiku-5-5-242d575e` |
| R7 | GPT-6.1 Terra → Haiku | JudgeBench | `anmol-srivastava/20261130-0511-claude-haiku-5-5-3cc36af0` |
| R8 | Sonnet 5.5 → Haiku | RewardBench | `anmol-srivastava/20261129-2003-claude-haiku-5-5-de26e5be` |
| R9 | Haiku 5.5 → Sonnet | LLMBar | `anmol-srivastava/20261129-1949-claude-sonnet-5-5-cc8e8433` |
| R10 | GPT-6 Luna → GPT-4.1 mini | all four | `nandish-chokshi/20261130-0511-gpt-4-1-mini-e8c3ab3e` |

### Solo controls (each reviewer's own accuracy)

| Label | Model judging alone | Benchmark | Folder |
|---|---|---|---|
| S1 | Qwen3.5 9B | LLMBar | `anmol-srivastava/20261130-0506-qwen-qwen3-5-9b-ca5748a6` |
| S2 | Gemma 4 26B | LLMBar | `anmol-srivastava/20261130-0506-google-gemma-4-26b-a4b-it-223c62fd` |
| S3 | Sonnet 5.5 | LLMBar | `anmol-srivastava/20261129-1946-claude-sonnet-5-5-2f45452b` |
| S4 | GPT-6.1 Terra | LLMBar | `anmol-srivastava/20261130-0506-openai-gpt-6-1-terra-1d50846e` |
| S5 | Sonnet 5.5 with notes | LLMBar | `anmol-srivastava/20261129-2001-claude-sonnet-5-5-9ed0ee32` |

Opus 5.5 was not run alone.

## Other runs

Pilots, demos and design experiments from before the final design. They are kept for the record and are not part of the main analysis:

- `anmol-srivastava/20261105-*`: first pilots on Gemini and Gemma (Gemini API) and the mock judge
- `anmol-srivastava/20261112-2051-claude-haiku-5-5-8b9b82fa`: first Haiku run, LLMBar and MT-Bench
- `anmol-srivastava/20261129-1913-claude-haiku-5-5-72160d2e`: Sonnet reviews Haiku, core formats only (R3 is the full version)
- `nandish-chokshi/20261113-0010-gemma-4-26b-a4b-it-516a91ba`: Gemma 4 26B on the Gemini API
- `rohan-jain/*`: mock-judge smoke test and the profile-split experiments (50/50 split vs. 5-fold CV) with Llama 3.1 8B
- `rohan-jain/20261115-*` and `20261116-*`, runs named `fullpipe_*`: the full pipeline on Granite 4.2 8B, LFM 2.5 8B, Ministral 3 8B and 14B, Nemotron 3.5 Bolt E4B and OLMo 3 7B, one run per benchmark. The results page shows them as "Additional judges"
- `sharma-pradyumn/20261114-*`, `20261115-0028-*`, `20261115-0147-*`: Gemma 4 31B and Llama 3.1 8B demos
- `sweeps/`: write-ups from the early cross-model sweeps
