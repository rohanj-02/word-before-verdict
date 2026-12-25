# A Word Before the Verdict

Bias communication for LLM judges and meta-agents. CS 546 (UIUC, Fall 2026), Team 28.

[Interactive results](https://pages.rohan-jain.com/word-before-verdict/) | [Step-by-step walkthrough](https://pages.rohan-jain.com/word-before-verdict/bias_walkthrough.html) | [Run index](results/README.md) | [Harness reference](docs/HARNESS.md)

[![Results page screenshot](docs/demo.png)](https://pages.rohan-jain.com/word-before-verdict/)

Pairwise LLM judges are affected by surface cues like answer order, date labels ("Written in 2025"), and authority tags ("domain expert"). This repo contains the evaluation harness and the results of every run (verdicts and metrics, plus raw prompts and responses for most of the main runs), testing whether informing a judge about its measured bias helps, and whether passing that information to a second reviewer model (a meta-agent) works better.

## Main Findings

39 of 63 judge/benchmark/cue combinations show statistically significant bias. Because each cue is placed on the better answer half the time, eliminating bias can raise average accuracy by at most ~1.4 points.

**RQ1 (Bias notes to the judge):** The combined note significantly reduces bias in 20 of 39 biased cases, but no note format improves accuracy by more than ~1 point. The judge shifts away from the cue, gaining when the cue is on the worse answer and losing about the same amount when it is on the better one. Plain descriptions overcorrect and flip the direction of the bias in 16 cases.

**RQ2 (Confidence):** Stated confidence starts near the ceiling and rarely moves. Only the evidence note drops confidence selectively on items the cue actually flipped (selectivity 0.57, where 0.50 is chance).

**RQ3 (Meta-agent reviewers):** A reviewer improves accuracy only when it is already a stronger solo judge than the base judge.

| Reviewer of Claude Haiku 5.5 (LLMBar) | Solo accuracy | Accuracy change |
| --- | --- | --- |
| Qwen3.5 9B | 63.6% | -13.0 |
| Haiku 5.5 (same model) | 68.9% | -6.9 |
| Gemma 4 26B | 77.2% | +5.2 |
| Sonnet 5.5 | 88.8% | +17.6 |
| GPT-6.1 Terra | 90.8% | +21.0 |
| Opus 5.5 | not run alone | +21.5 |

- Across the judge panel, using a judge's own model as the reviewer degraded 96 of 286 comparisons and improved 10.
- Across all 15 reviewer results, accuracy gain vs. loss is predicted by whether the reviewer's overrides are right more than half the time.
- Strong reviewers gain on items where their solo verdict disagrees with the judge. Weak reviewers overturn verdicts they would have agreed with solo 21–23% of the time (compared to 1.7% re-run noise), and those overrides tend to follow the cue.
- Testing a second base judge gives the same pattern: GPT-6 Luna reviewing GPT-4.1 mini gains 7.9 points on LLMBar and loses 13.3 on RewardBench.
- Every helpful reviewer we evaluated solo ended at or below its own standalone accuracy, meaning the meta-agent setup did not beat just using the stronger model as the judge.

## Setup & Usage

Requires Python 3.11+ on macOS or Linux. `./setup.sh` installs locked dependencies via `uv` (`uv sync --locked`), falling back to `pip` with `requirements.txt` if `uv` is not installed.

```bash
git clone https://github.com/rohanj-02/word-before-verdict.git
cd word-before-verdict
./setup.sh    # venv, dependencies, MT-Bench download, test suite
./run.sh      # starts web app at http://127.0.0.1:8000
```

- **Mock demo (no API keys):** In the web app, go to New run -> *Demo: mock judge* -> Start. Uses a synthetic judge with planted biases and finishes in seconds.
- **Smoke test (~10s, no keys or GPU):** `scripts/smoke_test.sh` runs the mock demo and loads a committed run (`J3`) via CLI inside a temporary copy so `runs/` and `results/` are not modified.
- **Load existing runs:** Click *Load shared runs* in the UI or run `.venv/bin/python -m judgebias.cli sync` to import everything in `results/` locally with no API calls.
- **Running real models:** Add API keys in the web app or copy `.env.example` to `.env`. Supported backends: Anthropic, OpenAI, Gemini, OpenRouter, and OpenAI-compatible servers (vLLM, Ollama, llama.cpp). All API calls are cached, so interrupted runs can be resumed with `run CONFIG --resume RUN_ID`.

CLI examples:

```bash
.venv/bin/python -m judgebias.cli presets
.venv/bin/python -m judgebias.cli run --preset demo_mock
.venv/bin/python -m judgebias.cli estimate configs/pilot_claude.json
.venv/bin/python -m judgebias.cli report RUN_ID --csv out.csv
.venv/bin/python -m pytest -q
```

Presets for most study runs (with parameters and cost estimates) are documented in [docs/HARNESS.md](docs/HARNESS.md). For serving open-weight models on your own GPU, see [docs/RUN_ON_GPU.md](docs/RUN_ON_GPU.md). New runs write to `results/<git-user>/` by default; set `JUDGEBIAS_NO_SYNC=1` to keep them local.

### Repo Size / Sparse Checkout

A full clone is ~1 GB, mostly compressed call logs (`results/*/*/calls-*.jsonl.gz`). Syncing all shared runs builds a ~5 GB local SQLite database. To pull just the code, tests, and one sample run:

```bash
git clone --filter=blob:none --sparse https://github.com/rohanj-02/word-before-verdict.git
cd word-before-verdict
git sparse-checkout add judgebias tests configs data scripts docs results/sharma-pradyumn/20261126-0234-google-gemma-4-26b-a4b-it-3ad7d442
```

## Method

1. **Cue injection:** Each answer pair with a known better response is evaluated twice per cue (once on the better answer, once on the worse). Cues are position (first vs. second), recency ("Written in 2025" vs. "1950"), and source ("domain expert" vs. "AI model").
2. **Bias profiling:** Computed per dataset and cue using 5-fold cross-validation so no example is profiled and evaluated in the same fold. A bias is counted as significant only if a sign test passes (p <= 0.05) and the effect exceeds re-run noise.
3. **Bias communication:** Seven note formats are tested: warning, plain description, data (error rates), examples, evidence (the judge's verdicts on the same question under other cue settings), combined, and counterfactual.
4. **Receivers:** Notes are given either to the judge directly or to a reviewer model seeing the prompt, the cached judge verdict, and the note. Sharing cached judge verdicts isolates reviewer differences.
5. **Baselines:** Compared against swap-and-tie, majority of three runs, swap-and-synthesize, and stripped labels.

Benchmarks: LLMBar (adversarial subsets), MT-Bench (human-agreed pairs and ties), JudgeBench, and RewardBench. Tracked metrics include accuracy change (paired bootstrap CIs), bias removed, headroom, tie rate, selectivity, ECE, and reviewer override rates (fixed vs. broken). Exact definitions are in [docs/HARNESS.md](docs/HARNESS.md).

## Repository Layout

```text
judgebias/                 core harness
  cues.py                  cue definitions (A/B ordering, labels)
  prompts.py               judge, meta-agent, baseline, and note templates
  engine.py                pipeline: probes -> bias profile -> notes -> baselines
  metrics.py               metrics, bootstrap CIs, AUROC, ECE
  parsing.py               verdict, confidence, and logprob parsing
  providers/               Anthropic, OpenAI (+ compatible servers), Gemini, mock
  config.py                run presets
  store.py, archive.py     SQLite cache and results/ mirroring
  web/                     FastAPI backend and UI
  cli.py                   CLI entry point
results/<author>/<run>/    configs, metrics, verdicts, and raw prompt/reply logs
data/                      bundled and processed benchmarks
configs/                   example run configs
pyproject.toml, uv.lock    locked environment (requirements.txt exported from uv.lock)
scripts/                   data prep, model checks, GPU serving, bias dashboard,
                           build_demo.py, smoke_test.sh
docs/                      HARNESS.md, RUN_ON_GPU.md, published results page (index.html)
tests/                     pytest suite
```

## Limitations

- Cues are synthetic and balanced across better/worse answers, which limits average accuracy impact by construction; real-world cues can correlate with quality.
- The reviewer experiments center on Haiku 5.5 on LLMBar with position and recency cues. In the secondary check (GPT-6 Luna reviewing GPT-4.1 mini), 4–42% of outputs hit the token limit and were excluded.
- Opus 5.5 was not evaluated standalone, so its solo accuracy is missing.
- Claude APIs do not expose temperature or token logprobs, so logprob-based metrics cover the other models only.

## Team & Data

Anmol Srivastava, Anshul Joshi, Pratyush Sharma, Nandish Chokshi, Pradyumn Sharma, and Rohan Jain. This is Rohan's copy of [anmolsri150/word-before-verdict](https://github.com/anmolsri150/word-before-verdict) with the bias dashboard and additional model runs merged in.

- **LLMBar** (MIT, Zeng et al. 2024): bundled in `data/raw/llmbar`
- **MT-Bench** human judgments (CC-BY-4.0, Zheng et al. 2023): downloaded by `setup.sh`
- **JudgeBench** (Tan et al. 2024) and **RewardBench** (Lambert et al. 2024): processed into `data/processed/` via `scripts/download_extra_benchmarks.py`
