"""
fetch.py: downloads fundamentals and prices from Yahoo Finance. The only module that uses the network.

    python fetch.py            download a fresh snapshot from Yahoo Finance into data/

The rest of the project reads the saved files in data/, so results and tests can be
reproduced offline.
"""
from __future__ import annotations

import json
import time
from pathlib import Path

import pandas as pd

DATA = Path(__file__).parent / "data"
BENCHMARK = "^NSEI"
INFO = ["longName", "industry", "regularMarketTime", "regularMarketPrice", "marketCap", "averageVolume",
        "totalRevenue", "ebitda", "netIncomeToCommon", "totalDebt", "totalCash", "enterpriseValue",
        "enterpriseToEbitda", "trailingPE", "beta", "mostRecentQuarter"]
ANNUAL = ["OperatingRevenue", "TotalRevenue", "CostOfRevenue", "NormalizedEBITDA", "ReconciledDepreciation",
          "NetIncome", "InterestExpense", "TaxProvision", "OperatingCashFlow", "CapitalExpenditure", "TotalDebt",
          "StockholdersEquity", "MinorityInterest", "AccountsReceivable", "Inventory", "AccountsPayable",
          "CashCashEquivalentsAndShortTermInvestments", "OrdinarySharesNumber"]


def universe() -> pd.DataFrame:
    return pd.read_csv(DATA / "universe.csv", keep_default_na=False).set_index("symbol")


def annual_statements(ticker) -> dict[str, dict[str, float]]:
    """Merge the three yearly statements into {line item: {year end: value}}."""
    frames = [ticker.get_income_stmt(), ticker.get_balance_sheet(), ticker.get_cashflow()]
    out: dict[str, dict[str, float]] = {}
    for df in frames:
        for item in df.index.intersection(ANNUAL):
            row = df.loc[item].dropna()
            out[item] = {pd.Timestamp(d).strftime("%Y-%m-%d"): float(v) for d, v in sorted(row.items())}
    return out


def closes(ticker, period: str = "3y") -> pd.Series:
    s = ticker.history(period=period, auto_adjust=True)["Close"]
    s.index = pd.to_datetime(s.index).strftime("%Y-%m-%d")
    return s


def download(pause: float = 0.5) -> tuple[dict, pd.DataFrame]:
    import yfinance as yf
    facts, prices = {}, {}
    for symbol, row in universe().iterrows():
        print("fetching", symbol)
        t = yf.Ticker(symbol)
        info = {k: t.info.get(k) for k in INFO if t.info.get(k) is not None}
        if row.quote_symbol:                       # the main quote is inactive, use the active ticker
            live = yf.Ticker(row.quote_symbol).info
            info.pop("marketCap", None)
            info.update({k: live[k] for k in ("regularMarketPrice", "regularMarketTime", "averageVolume") if live.get(k)})
        facts[symbol] = {"info": info, "annual": annual_statements(t)}
        prices[symbol] = closes(yf.Ticker(row.price_symbol or symbol))
        time.sleep(pause)
    prices[BENCHMARK] = closes(yf.Ticker(BENCHMARK))
    return facts, pd.DataFrame(prices).sort_index()


def save(facts: dict, prices: pd.DataFrame) -> None:
    (DATA / "fundamentals.json").write_text(json.dumps(facts, indent=1), encoding="utf-8")
    prices.round(2).to_csv(DATA / "prices.csv", index_label="date")


def load() -> tuple[dict, pd.DataFrame]:
    facts = json.loads((DATA / "fundamentals.json").read_text(encoding="utf-8"))
    return facts, pd.read_csv(DATA / "prices.csv", index_col="date", parse_dates=True)


if __name__ == "__main__":
    save(*download())
    print("saved to", DATA)
