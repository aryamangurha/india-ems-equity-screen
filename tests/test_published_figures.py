"""The README and the project page quote results. These tests fail if the quoted figures no
longer match the saved outputs or the settings used in the code."""
import inspect
import json
from pathlib import Path

import pandas as pd

import fetch
import screen as s

ROOT = Path(__file__).parents[1]
README = (ROOT / "README.md").read_text(encoding="utf-8")
PAGE = (ROOT / "docs" / "index.html").read_text(encoding="utf-8")
D = pd.read_csv(ROOT / "results" / "screen.csv")


def test_universe_date_and_simulation_count():
    u = fetch.universe()
    assert (u.group == "ems").sum() == 17 and len(u) == 30 and len(D) == 15
    assert inspect.signature(s.fragility).parameters["draws"].default == 10_000
    date = f"{pd.Timestamp(D.price_date.max()):%d %B %Y}"
    for text in (README, PAGE):
        assert "15 largest companies" in text and "universe of 17" in text and "10,000 random" in text and date in text


def test_cash_conversion_and_filters():
    cash = json.loads((ROOT / "results" / "sector_cash.json").read_text())
    assert f"{cash['share']:.1%} of EBITDA" in README and f"{cash['share_without_biggest']:.1%}" in README
    assert D[D.gates_passed == 5].name.tolist() == ["Dixon", "Centum"]
    assert D.iloc[0]["name"] == "Panache" and D.iloc[0].gates_passed == 3


def test_ranking_table():
    for r in D.itertuples():
        assert f"| {r.rank} | {r.name} | " in README
        assert f" | {r.score + 1e-9:.1f} | {r.gates_passed} | " in README
