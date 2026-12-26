from pathlib import Path

import numpy as np
import pandas as pd
import pytest

import fetch
import screen as s

D = s.screen("ems")


def test_exactly_the_fifteen_largest_are_kept():
    full = s.build("ems")
    assert len(D) == 15
    assert D.mcap.min() >= full.mcap.nlargest(16).iloc[-1]


def test_enterprise_value_adds_up():
    d = D.loc["DIXON.NS"]
    facts = fetch.load()[0]["DIXON.NS"]
    assert d.ev == pytest.approx(d.mcap + d.net_debt + s.last(s.annual(facts, "MinorityInterest")))


def test_percentiles_run_from_worst_to_best():
    x = pd.Series([3.0, 1.0, 2.0, np.nan])
    assert s.percentile(x, True).tolist()[:3] == [100, 0, 50]
    assert s.percentile(x, False).tolist()[:3] == [0, 100, 50]
    assert np.isnan(s.percentile(x, True).iloc[3])


def test_loss_makers_rank_below_expensive_profit_makers():
    y = s.percentile(D.earnings_yield, True)
    assert y[D.profit < 0].max() < y[D.profit > 0].min()


def test_a_missing_pillar_passes_its_weight_on():
    p = pd.DataFrame({"Growth": [50.0], "Returns": [50.0], "Cash generation": [50.0], "Valuation": [50.0], "Momentum": [np.nan]})
    assert s.combine(p).iloc[0] == pytest.approx(50)


def test_stale_quotes_stop_the_run(monkeypatch):
    facts, prices = fetch.load()
    facts["DIXON.NS"]["info"]["regularMarketTime"] -= 60 * 86400
    monkeypatch.setattr(fetch, "load", lambda: (facts, prices))
    with pytest.raises(ValueError, match="DIXON"):
        s.build("ems")


def test_a_company_with_net_cash_passes_the_debt_gate():
    row = pd.DataFrame({"net_debt": [-100.0], "ebitda": [-5.0]})
    assert s.GATES["Net debt below 3x EBITDA"](row).iloc[0]


class FakeTicker:
    """Stands in for yfinance.Ticker, returning tables in the same shape."""
    def __init__(self, symbol):
        self.symbol = symbol
        self.info = {"longName": symbol, "regularMarketPrice": 100.0, "regularMarketTime": 1798106887, "marketCap": 5e9,
                     "totalRevenue": 2e9, "noise": "dropped"}

    def _table(self, *items):
        days = pd.to_datetime(["2026-03-31", "2025-03-31"])
        return pd.DataFrame({d: {k: 1e9 for k in items} for d in days})

    def get_income_stmt(self): return self._table("OperatingRevenue", "NetIncome", "SomethingElse")
    def get_balance_sheet(self): return self._table("TotalDebt")
    def get_cashflow(self): return self._table("OperatingCashFlow")

    def history(self, period, auto_adjust):
        i = pd.date_range("2026-12-21", periods=3, tz="Asia/Kolkata")
        return pd.DataFrame({"Close": [1.0, 2.0, 3.0]}, index=i)


def test_download_builds_the_same_shape_as_the_snapshot(monkeypatch):
    import yfinance
    monkeypatch.setattr(yfinance, "Ticker", FakeTicker)
    facts, prices = fetch.download(pause=0)
    assert set(facts) == set(fetch.universe().index)
    assert facts["DIXON.NS"]["annual"]["OperatingRevenue"] == {"2025-03-31": 1e9, "2026-03-31": 1e9}
    assert "noise" not in facts["DIXON.NS"]["info"] and "SomethingElse" not in facts["DIXON.NS"]["annual"]
    assert "marketCap" not in facts["VINYAS.NS"]["info"]          # rebuilt from the live price instead
    assert list(prices.index) == ["2026-12-21", "2026-12-22", "2026-12-23"] and fetch.BENCHMARK in prices


@pytest.mark.filterwarnings("ignore")
def test_excel_scores_agree_with_python():
    import openpyxl
    ws = openpyxl.load_workbook(Path(__file__).parents[1] / "results" / "india_ems_screen.xlsx", data_only=True)["Score"]
    rows = {r[1]: r for r in ws.iter_rows(min_row=6, max_row=20, values_only=True)}
    if rows["Dixon"][7] is None:
        pytest.skip("rebuilt by Python: open the file in Excel and save it once, so it holds calculated values")
    for d in D.itertuples():
        assert rows[d.name][0] == d.rank and rows[d.name][7] == pytest.approx(d.score, abs=0.01)
