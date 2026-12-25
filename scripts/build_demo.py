"""Build docs/index.html, the static results page that GitHub Pages serves.

    python scripts/build_demo.py              # writes docs/index.html
    python scripts/build_demo.py --out x.html

Loads the committed runs from results/ into a temporary database (your runs/judgebias.db is not touched), lets
scripts/bias_dashboard.py turn them into per-item statistics, adds the reviewer comparison, and writes one HTML file
with the data inside. No API keys, no model calls, no server.
"""
from __future__ import annotations

import argparse
import gzip
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import bias_dashboard  # noqa: E402
from judgebias import archive, combine  # noqa: E402
from judgebias.store import Store  # noqa: E402

RESULTS = ROOT / "results"
REPO = "https://github.com/rohanj-02/word-before-verdict"
TEAM_REPO = "https://github.com/anmolsri150/word-before-verdict"

TITLE = "A Word Before the Verdict"
DESCRIPTION = "Bias communication for LLM judges and meta-agents: results across 7 LLM judges, 4 benchmarks, and 3 injected cues."

HAIKU = "anmol-srivastava/20261116-0802-claude-haiku-5-5-421e6641"
JUDGES = [  # runs J1 to J7 in results/README.md, in the paper's order
    HAIKU,
    "nandish-chokshi/20261116-2308-gpt-4-1-mini-7c8bb374",
    "sharma-pradyumn/20261126-0234-google-gemma-4-26b-a4b-it-3ad7d442",
    "pratyush-sharma/20261115-1416-qwen-qwen3-5-9b-eb3557a1",
    "nandish-chokshi/20261115-0523-qwen3-8b-3cd92691",
    "sharma-pradyumn/20261115-2303-llama3-1-8b-510eeba8",
    "anshuljoshi/20261116-0559-deepseek-r1-7b-324fae43",
]
REVIEWERS = [  # (name, run reviewing Haiku's LLMBar verdicts, run judging alone), weaker to stronger; R1-R5, S1-S4
    ("Qwen3.5 9B", "anmol-srivastava/20261130-0503-claude-haiku-5-5-1a45879f",
     "anmol-srivastava/20261130-0506-qwen-qwen3-5-9b-ca5748a6"),
    ("Haiku 5.5 (same model)", HAIKU, HAIKU),
    ("Gemma 4 26B", "anmol-srivastava/20261130-0504-claude-haiku-5-5-5dcf8c46",
     "anmol-srivastava/20261130-0506-google-gemma-4-26b-a4b-it-223c62fd"),
    ("Sonnet 5.5", "anmol-srivastava/20261129-1918-claude-haiku-5-5-64d06cba",
     "anmol-srivastava/20261129-1946-claude-sonnet-5-5-2f45452b"),
    ("GPT-6.1 Terra", "anmol-srivastava/20261130-0505-claude-haiku-5-5-38a76d99",
     "anmol-srivastava/20261130-0506-openai-gpt-6-1-terra-1d50846e"),
    ("Opus 5.5", "anmol-srivastava/20261129-1955-claude-haiku-5-5-079595fb", None),
]
REVIEW_CUES = ("position", "recency")   # the two cues Haiku is biased on in LLMBar
FILES = ("run.json", "metrics.json", "evals.jsonl.gz")   # the raw call logs are not needed for the statistics


def copy_runs(folders: list[str], dest: Path) -> None:
    for f in folders:
        for name in FILES:
            src = RESULTS / f / name
            if not src.exists():
                raise SystemExit(f"missing results/{f}/{name}: this needs a full checkout of results/")
            (dest / f).mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dest / f / name)


def read_evals(folder: str) -> list[dict]:
    with gzip.open(RESULTS / folder / "evals.jsonl.gz", "rt") as fh:
        return [json.loads(line) for line in fh]


def _failed(row: dict) -> bool:
    extra = row.get("extra") or {}
    extra = json.loads(extra) if isinstance(extra, str) else extra
    return bool(extra.get("api_error") or extra.get("pending"))


def _acc(rows) -> float | None:
    rows = list(rows)
    return round(100 * sum(r["correct"] or 0 for r in rows) / len(rows), 1) if rows else None


def _pull(verdicts: dict) -> float:
    """Mean over cues of P(picks the worse answer | cue on it) - P(picks it | cue on the better one), in points."""
    per_cue = []
    for cue in REVIEW_CUES:
        d = [(verdicts[(i, cue, "cue_on_bad")]["content"] == "bad") - (verdicts[(i, cue, "cue_on_good")]["content"] == "bad")
             for i in {k[0] for k in verdicts if k[1] == cue}
             if (i, cue, "cue_on_bad") in verdicts and (i, cue, "cue_on_good") in verdicts]
        per_cue.append(sum(d) / len(d))
    return round(100 * sum(per_cue) / len(per_cue), 1)


def reviewer_row(rows: list[dict], solo: list[dict] | None) -> dict:
    """One row of the reviewer comparison (Table 3 of the paper): no note, LLMBar, averaged over both cues."""
    def pick(receiver):
        return {(r["item_id"], r["cue"], r["assignment"]): r for r in rows
                if r["dataset"] == "llmbar" and r["cue"] in REVIEW_CUES and r["receiver"] == receiver
                and r["condition"] == "none" and not _failed(r)}
    judge, final = pick("judge"), pick("meta")
    both = [(bool(judge[k]["correct"]), bool(final[k]["correct"])) for k in final if k in judge]
    alone = [r for r in solo or [] if r["dataset"] == "llmbar" and r["cue"] == "nocue" and r["receiver"] == "judge"
             and r["condition"] == "none" and not _failed(r)]
    j, f = _acc(judge.values()), _acc(final.values())
    exact = 100 * (sum(b for _, b in both) - sum(a for a, _ in both)) / len(both)
    return {"alone": _acc(alone), "judge": j, "final": f, "delta": round(exact, 1),
            "fixed": sum(b and not a for a, b in both), "broke": sum(a and not b for a, b in both),
            "pull0": _pull(judge), "pull": _pull(final)}


def build() -> dict:
    os.environ["JUDGEBIAS_NO_SYNC"] = "1"
    extra = sorted(str(p.parent.relative_to(RESULTS)) for p in RESULTS.glob("rohan-jain/*/run.json")
                   if json.loads(p.read_text()).get("name", "").startswith("fullpipe_"))
    if not extra:
        raise SystemExit("missing results/rohan-jain/ sweep runs: this needs a full checkout of results/")
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        copy_runs(JUDGES, tmp / "paper")
        copy_runs(extra, tmp / "extra")
        bias_dashboard.DB = tmp / "demo.db"
        store = Store(bias_dashboard.DB)
        archive.import_all(store, tmp / "paper")
        paper_ids = [r["id"] for r in store.list_runs()]
        archive.import_all(store, tmp / "extra")
        combine.combine(store)
        by_model = {m["model"]: m for m in bias_dashboard.build(paper_ids)["models"]}
        order = [json.loads((RESULTS / f / "run.json").read_text())["config"]["judge"]["model"] for f in JUDGES]
        data = bias_dashboard.build(None)       # None = every combined full-pipeline run
    data["models"] = [by_model[m] for m in order] + sorted(data["models"], key=lambda m: m["label"])
    del data["db"], data["generated"]           # a local path, and a timestamp that would change on every build
    for m in data["models"]:
        del m["updated"]
    data["site"] = {"repo": REPO, "team_repo": TEAM_REPO, "paper": order,
                    "reviewers": [{"name": n, **reviewer_row(read_evals(r), read_evals(s) if s else None)}
                                  for n, r, s in REVIEWERS]}
    return data


def page() -> str:
    """The dashboard page with the data, and a title and description that link previews can read."""
    html = bias_dashboard.page_with(build())
    old = "<title>Judge bias: profiles and what fixes them</title>"
    assert old in html
    return html.replace(old, f"""<title>{TITLE}</title>
<meta name="description" content="{DESCRIPTION}">
<meta property="og:title" content="{TITLE}">
<meta property="og:description" content="{DESCRIPTION}">""", 1)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, default=ROOT / "docs" / "index.html")
    a = ap.parse_args()
    a.out.write_text(page())
    print(f"wrote {a.out} ({a.out.stat().st_size / 1e6:.1f} MB)")


if __name__ == "__main__":
    main()
