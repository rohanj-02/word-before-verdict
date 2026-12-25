# A Word Before the Verdict

**Bias communication for LLM judges and meta-agents.** CS 546 (UIUC, Fall 2026), Team 28.

**[Open the interactive results](https://pages.rohan-jain.com/word-before-verdict/)** · [How a judge is tested, step by step](https://pages.rohan-jain.com/word-before-verdict/bias_walkthrough.html)

[![The results page: the three findings and the table of reviewers of Claude Haiku 5.5](docs/demo.png)](https://pages.rohan-jain.com/word-before-verdict/)

LLM judges pick the better of two answers, and they get swayed by things that shouldn't matter: which answer comes first, a "Written in 2025" label, a "domain expert" tag. We asked whether it helps to **tell a judge about its own measured bias**, and whether that note works better given to the judge itself or to a **second model that reviews the verdict** (a meta-agent).

This repo holds the test harness and every run we made, with its exact prompts, replies and scores.

| You want to... | Go to |
|---|---|
| Explore the results in the browser | [Interactive results](https://pages.rohan-jain.com/word-before-verdict/) |
| See the findings in one screen | [Findings](#findings) below |
| Look up which run is which | [`results/README.md`](results/README.md) |
| Run the harness yourself | [Quick start](#quick-start) |
| Full harness reference (presets, metrics, every option) | [`docs/HARNESS.md`](docs/HARNESS.md) |

## Findings

**The biases are real but cost little accuracy on average.** 39 of 63 judge, benchmark and cue combinations show a significant bias. Because each cue sits on the better answer exactly half the time, removing a bias can raise average accuracy by at most about 1.4 points.

**RQ1: telling the judge removes bias, not errors.** The combined note removes the bias in 20 of 39 biased cases, yet no note raises accuracy by more than about a point. The note makes the judge lean away from the cue: it gains when the cue is on the worse answer and loses about as much when it is on the better one. A plain description overshoots and flips the bias in 16 cases.

**RQ2: confidence barely moves.** Stated confidence is already near the ceiling. The evidence note is the only one whose confidence drop is aimed at the items the cue flipped (selectivity 0.57, where 0.5 is chance).

**RQ3: a reviewer helps only if it is a better judge than the judge.**

| Reviewer of Claude Haiku 5.5 (LLMBar) | Reviewer's own accuracy | Accuracy change |
|---|---|---|
| Qwen3.5 9B | 63.6% | −13.0 |
| Haiku 5.5 (same model) | 68.9% | −6.9 |
| Gemma 4 26B | 77.2% | +5.2 |
| Sonnet 5.5 | 88.8% | +17.6 |
| GPT-6.1 Terra | 90.8% | +21.0 |
| Opus 5.5 | not run alone | +21.5 |

- A same-model reviewer made 96 of 286 comparisons worse and 10 better.
- The rule "a reviewer helps when its overrides are right more than half the time" predicts gain vs. loss in 15 of 15 reviewer results.
- Item by item, a strong reviewer's gain comes from items where its own solo verdict differs from the judge's. Weak reviewers overturn verdicts they would have agreed with (about 21 to 23% of the time, against 1.7% re-run noise), and those overrides lean toward the cue.
- A second judge shows the same rule: GPT-6 Luna reviewing GPT-4.1 mini gains 7.9 points on LLMBar and loses 13.3 on RewardBench.
- Each helpful reviewer we could check lands at or below its own solo accuracy, so in our data a stronger reviewer adds nothing beyond using that model as the judge.

## Quick start

Needs Python 3.11+ on macOS or Linux. With [uv](https://docs.astral.sh/uv/) installed, `setup.sh` installs the exact versions in `uv.lock` (`uv sync --locked`); without it, pip uses `requirements.txt`, which is exported from the same lock.

```bash
git clone https://github.com/rohanj-02/word-before-verdict.git
cd word-before-verdict
./setup.sh      # virtualenv, dependencies, MT-Bench download, test suite
./run.sh        # web app at http://127.0.0.1:8000
```

1. **Free first run:** in the app, New run → **Demo: mock judge** → Start. It uses a fake judge with planted biases, finishes in seconds and fills every table.
2. **Load our runs:** click **Load shared runs** (or `.venv/bin/python -m judgebias.cli sync`). Every run in `results/` appears in the app with its results, prompts and replies, at no API cost.
3. **Check it works, no keys or GPU (about 10 seconds):** `scripts/smoke_test.sh` runs the mock-judge demo and loads one of our committed runs (J3) through the command line, in a scratch copy, so `runs/` and `results/` stay untouched.
4. **Real models:** add keys under **API keys** in the app, or copy `.env.example` to `.env`. Click **Estimate calls** before starting anything large.

Supported backends: Anthropic, OpenAI, Gemini, OpenRouter, and any OpenAI-compatible server (vLLM, Ollama, llama.cpp). Every call is cached, so resuming or extending a run only pays for new calls.

From the command line:

```bash
.venv/bin/python -m judgebias.cli presets                    # list ready-made run designs
.venv/bin/python -m judgebias.cli run --preset demo_mock     # run one
.venv/bin/python -m judgebias.cli estimate configs/pilot_claude.json
.venv/bin/python -m judgebias.cli report RUN_ID --csv out.csv
.venv/bin/python -m pytest -q                                # tests, no keys or network needed
```

Runs you start are saved under `results/<your git name>/` so the team can share them; set `JUDGEBIAS_NO_SYNC=1` to keep a run local.

### Full runs

Each model in the study has a preset with the full design (`judgebias.cli presets`; settings and approximate costs in [`docs/HARNESS.md`](docs/HARNESS.md#rerun-presets-the-full-design-after-run-7)). Run `estimate` first, then `run --preset <id>`. Every call is cached, so `run --resume RUN_ID` finishes an interrupted run without paying twice. Open-weight models on your own GPU: [`docs/RUN_ON_GPU.md`](docs/RUN_ON_GPU.md).

### Repository size

A full clone is about 1 GB, almost all of it call logs (`results/*/*/calls-*.jsonl.gz`). For the code, tests and one example run only:

```bash
git clone --filter=blob:none --sparse https://github.com/rohanj-02/word-before-verdict.git
cd word-before-verdict
git sparse-checkout add judgebias tests configs data scripts docs results/sharma-pradyumn/20261126-0234-google-gemma-4-26b-a4b-it-3ad7d442
```

Loading every run into the app (**Load shared runs**) builds a local database of about 5 GB.

## How it works

1. **Inject a cue.** Each answer pair (with a known better answer) is judged twice per cue: cue on the better answer, then on the worse one. Cues: **position** (which answer is first), **recency** ("Written in 2025" vs. "1950"), **source** ("domain expert" vs. "AI model").
2. **Measure the judge's own bias.** A bias profile per dataset and cue, built with 5-fold cross-validation so no item is both profiled and evaluated. A bias counts only if a sign test passes (p ≤ 0.05) and it exceeds re-run noise.
3. **Tell it.** Seven note formats: warning, plain description, data (error rates), examples, evidence (this question's verdicts under other cue settings), combined, counterfactual.
4. **Choose the receiver.** The note goes to the judge, or to a reviewer that sees the question, the judge's verdict and the note. Every reviewer reviews the same cached judge verdicts, so differences come from the reviewer alone.
5. **Compare** against four baselines from earlier work: swap and tie, majority of three runs, swap and synthesize, and labels removed.

Benchmarks: LLMBar (adversarial subsets), MT-Bench (human-agreed pairs and ties), JudgeBench and RewardBench. Metrics: accuracy change with paired bootstrap CIs, bias removed, headroom, tie rate, selectivity, ECE, and for reviewers, overrides that fixed vs. broke a verdict. Definitions are in [`docs/HARNESS.md`](docs/HARNESS.md#metrics-table-2).

## Repository layout

```
judgebias/                 the harness
  cues.py                  cue definitions (what is shown as A/B, which labels)
  prompts.py               judge, meta-agent and baseline prompts; the note formats
  engine.py                probes -> bias profile -> notes -> baselines
  metrics.py               metrics, bootstrap CIs, AUROC, ECE
  parsing.py               strict verdict / confidence / logprob parsing
  providers/               Anthropic, OpenAI (+ compatible servers), Gemini, mock
  config.py                run presets, including every run in results/
  store.py, archive.py     local SQLite cache; runs mirrored as files in results/
  web/                     FastAPI app and UI
  cli.py                   command line
results/<author>/<run>/    every shared run: config, metrics, verdicts, exact prompts and replies
data/                      bundled and processed benchmarks
configs/                   example run configs
pyproject.toml, uv.lock    locked environment (requirements.txt is exported from uv.lock)
scripts/                   data preparation, model checks, serving open models locally, bias dashboard,
                           build_demo.py (builds the results page), smoke_test.sh
docs/                      harness reference, running on a GPU, the published results page (index.html)
tests/                     pytest suite
```

## Limitations

- Cues are injected and balanced, so the accuracy cost of a bias is small by design. Real-world cues may correlate with answer quality.
- The reviewer study uses one main judge (Haiku), mostly on LLMBar, with position and recency cues. The GPT-6 Luna run is a check on a second judge; 4 to 42% of its replies were cut off at the token limit and are excluded.
- Opus 5.5 was never run alone, so its own accuracy is unknown.
- Claude models expose no temperature or token probabilities, so token-probability results cover the other judges only.

More in [`docs/HARNESS.md`](docs/HARNESS.md#known-limitations).

## Team

Anmol Srivastava, Anshul Joshi, Pratyush Sharma, Nandish Chokshi, Pradyumn Sharma, Rohan Jain.

This is Rohan's copy of the team repository, [anmolsri150/word-before-verdict](https://github.com/anmolsri150/word-before-verdict), with the bias dashboard and extra model runs merged in.

## Data and licenses

- LLMBar (MIT, Zeng et al. 2024) is bundled in `data/raw/llmbar`.
- MT-Bench human judgments (CC-BY-4.0, Zheng et al. 2023) are downloaded by `setup.sh`.
- JudgeBench (Tan et al. 2024) and RewardBench (Lambert et al. 2024) are processed into `data/processed/` by `scripts/download_extra_benchmarks.py`.
