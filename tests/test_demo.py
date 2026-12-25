"""The static results page (docs/index.html) and the numbers scripts/build_demo.py computes for it."""
import json
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import build_demo  # noqa: E402

PAGE = ROOT / "docs" / "index.html"


def _ev(item, cue, asg, recv, content, **kw):
    return {"dataset": "llmbar", "item_id": item, "cue": cue, "assignment": asg, "receiver": recv, "condition": "none",
            "content": content, "correct": int(content == "good"), "extra": None, **kw}


def _pair(item, recv, on_bad, on_good):
    return [_ev(item, c, a, recv, v) for c in ("position", "recency")
            for a, v in (("cue_on_bad", on_bad), ("cue_on_good", on_good))]


def test_reviewer_row_counts_overrides_and_pull():
    # item 1: the cue misleads the judge and the reviewer repairs it; item 2: the reviewer breaks a right verdict
    rows = (_pair("1", "judge", "bad", "good") + _pair("1", "meta", "good", "good")
            + _pair("2", "judge", "good", "good") + _pair("2", "meta", "good", "bad"))
    solo = [_ev("1", "nocue", "base", "judge", "good"), _ev("2", "nocue", "base", "judge", "bad")]
    r = build_demo.reviewer_row(rows, solo)
    assert (r["judge"], r["final"], r["delta"]) == (75.0, 75.0, 0.0)
    assert (r["fixed"], r["broke"]) == (2, 2)
    assert (r["pull0"], r["pull"]) == (50.0, -50.0)
    assert r["alone"] == 50.0


def test_reviewer_row_without_a_solo_run_and_with_failed_calls():
    rows = _pair("1", "judge", "good", "good") + _pair("1", "meta", "good", "good")
    rows.append(_ev("9", "position", "cue_on_bad", "meta", None, extra=json.dumps({"api_error": "boom"})))
    r = build_demo.reviewer_row(rows, None)
    assert r["alone"] is None and r["final"] == 100.0


def test_missing_run_folder_is_named(tmp_path):
    with pytest.raises(SystemExit, match="results/nobody/no-run"):
        build_demo.copy_runs(["nobody/no-run"], tmp_path)


def _payload():
    m = re.search(r"window\.__DATA__ = (\{.*\});\n", PAGE.read_text())
    return json.loads(m.group(1).replace("<\\/", "</"))


def test_committed_page_matches_the_paper():
    d = _payload()
    assert len(d["models"]) == 13 and len(d["site"]["paper"]) == 7
    assert [m["model"] for m in d["models"][:7]] == d["site"]["paper"]
    rev = {r["name"]: r for r in d["site"]["reviewers"]}
    # Table 3 of the paper
    assert {k: (r["alone"], r["final"], r["delta"], r["fixed"], r["broke"], r["pull"]) for k, r in rev.items()} == {
        "Qwen3.5 9B": (63.6, 54.6, -13.0, 87, 194, 15.5),
        "Haiku 5.5 (same model)": (68.9, 60.7, -6.9, 65, 122, 22.3),
        "Gemma 4 26B": (77.2, 72.8, 5.2, 111, 68, 10.2),
        "Sonnet 5.5": (88.8, 85.2, 17.6, 174, 29, 1.0),
        "Opus 5.5": (None, 89.1, 21.5, 192, 15, 1.5),
        "GPT-6.1 Terra": (90.8, 88.6, 21.0, 193, 20, 2.4)}


def test_committed_page_has_no_local_paths():
    text = PAGE.read_text()
    assert "judgebias.db\"" not in json.dumps(_payload())
    assert not re.search(r"/Users/|/private/|/home/|/tmp/", text)
