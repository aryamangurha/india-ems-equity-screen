"""
screen.py: ranks and screens companies from a saved Yahoo Finance snapshot. No network access.

Steps
    1. rank the defined universe by market capitalisation and keep the 15 largest
    2. calculate every ratio from statement lines and the current price
    3. score five dimensions, apply five pass/fail filters, and test how sensitive the
       ranking is to the scoring weights

Money is in crore rupees (1 crore = 10 million).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

import fetch

CRORE = 1e7
TOP = 15

# pillar -> {metric: True if a bigger number is better}
PILLARS = {
    "Growth": {"sales_cagr": True, "ebitda_cagr": True},
    "Returns": {"roce": True, "ebitda_margin": True},
    "Cash generation": {"cash_conversion": True, "working_capital_days": False, "net_debt_to_ebitda": False},
    "Valuation": {"earnings_yield": True, "ebitda_yield": True},
    "Momentum": {"return_12_1": True, "return_6m": True},
}
WEIGHTS = {"Growth": .25, "Returns": .25, "Cash generation": .20, "Valuation": .20, "Momentum": .10}

GATES = {
    "Traded value of at least ₹5 crore a day": lambda d: d.traded_cr >= 5,
    "Positive EBITDA": lambda d: d.ebitda > 0,
    "Net debt below 3x EBITDA": lambda d: (d.net_debt <= 0) | ((d.net_debt < 3 * d.ebitda) & (d.ebitda > 0)),
    "Operating cash flow at least 50% of EBITDA": lambda d: d.cash_conversion >= .5,
    "One year of price history": lambda d: d.return_12_1.notna(),
}


# ------------------------------------------------------------------ reading the raw facts
def annual(facts: dict, item: str) -> pd.Series:
    s = pd.Series(facts["annual"].get(item, {}), dtype=float)
    s.index = pd.to_datetime(s.index)
    return s.sort_index() / (1 if item == "OrdinarySharesNumber" else CRORE)


def last(s: pd.Series, default=np.nan) -> float:
    return float(s.iloc[-1]) if len(s) else default


def cagr(s: pd.Series, years: int = 3) -> float:
    if len(s) <= years or s.iloc[-1 - years] <= 0 or s.iloc[-1] <= 0:
        return np.nan
    return float((s.iloc[-1] / s.iloc[-1 - years]) ** (1 / years) - 1)


def total_return(px: pd.Series, start: int, end: int = 0) -> float:
    """Return between `start` and `end` trading days ago."""
    px = px.dropna()
    return float(px.iloc[-1 - end] / px.iloc[-1 - start] - 1) if len(px) > start else np.nan


# ------------------------------------------------------------------ one company
def company(facts: dict, px: pd.Series, bench: pd.Series) -> dict:
    """
    Trailing twelve months where Yahoo has them, otherwise the last full year.
    Enterprise value is rebuilt here: Yahoo's own field can lag the share price by months.
    """
    i = facts["info"]
    a = lambda item: annual(facts, item)
    cr = lambda key: i[key] / CRORE if i.get(key) is not None else np.nan
    pick = lambda x, fallback: x if np.isfinite(x) else fallback

    sales, ebitda_y = a("OperatingRevenue"), a("NormalizedEBITDA")
    if not len(sales):
        sales = a("TotalRevenue")
    price = i.get("regularMarketPrice", np.nan)
    mcap = pick(cr("marketCap"), price * last(a("OrdinarySharesNumber")) / CRORE)
    revenue = pick(cr("totalRevenue"), last(sales))
    ebitda = pick(cr("ebitda"), last(ebitda_y))
    profit = pick(cr("netIncomeToCommon"), last(a("NetIncome")))
    debt = pick(cr("totalDebt"), last(a("TotalDebt"), 0.0))
    cash = pick(cr("totalCash"), last(a("CashCashEquivalentsAndShortTermInvestments"), 0.0))
    minority = last(a("MinorityInterest"), 0.0)
    ev = mcap + debt - cash + minority

    ebit = ebitda_y - a("ReconciledDepreciation")
    capital = a("StockholdersEquity") + a("MinorityInterest").reindex(a("StockholdersEquity").index).fillna(0) + a("TotalDebt")
    stuck = last(a("AccountsReceivable"), 0) + last(a("Inventory"), 0) - last(a("AccountsPayable"), 0)
    cfo = a("OperatingCashFlow")

    r = px.dropna().pct_change().dropna().iloc[-252:]
    both = pd.concat([r, bench.pct_change(fill_method=None)], axis=1, sort=True).dropna().iloc[-252:]
    year = px.dropna().iloc[-756:]
    return {
        "mcap": mcap, "price": price, "ev": ev, "yahoo_ev": cr("enterpriseValue"),
        "basis": "last 12 months" if i.get("totalRevenue") else "last full year",
        "sales": revenue, "ebitda": ebitda, "profit": profit, "net_debt": debt - cash,
        "sales_cagr": cagr(sales), "ebitda_cagr": cagr(ebitda_y),
        "roce": last(ebit) / float(capital.iloc[-2:].mean()) if len(capital) else np.nan,
        "ebitda_margin": ebitda / revenue,
        "cash_conversion": float(cfo.iloc[-3:].sum() / ebitda_y.iloc[-3:].sum()) if len(cfo) >= 3 else np.nan,
        "working_capital_days": stuck / last(sales) * 365,
        "net_debt_to_ebitda": (debt - cash) / ebitda if ebitda > 0 else np.nan,
        "earnings_yield": profit / mcap, "ebitda_yield": ebitda / ev,
        "pe": mcap / profit if profit > 0 else np.nan, "ev_ebitda": ev / ebitda if ebitda > 0 else np.nan,
        "return_12_1": total_return(px, 252, 21), "return_6m": total_return(px, 126),
        "return_1y": total_return(px, 252),
        "volatility": float(r.std() * np.sqrt(252)) if len(r) >= 200 else np.nan,
        "drawdown": float((year / year.cummax() - 1).min()) if len(year) >= 200 else np.nan,
        "beta": float(both.cov().iloc[0, 1] / both.iloc[:, 1].var()) if len(both) >= 200 else np.nan,
        "traded_cr": i.get("averageVolume", np.nan) * price / CRORE,
        "price_date": pd.Timestamp(i["regularMarketTime"], unit="s").normalize() if i.get("regularMarketTime") else pd.NaT,
    }


def build(group: str = "ems") -> pd.DataFrame:
    """
    group="ems"  the 17 companies that mainly manufacture electronics for other brands (default)
    group="all"  a wider list of 30 electronics hardware companies, including own-brand and defence
    """
    facts, prices = fetch.load()
    u = fetch.universe()
    if group == "ems":
        u = u[u.group == "ems"]
    rows = {s: company(facts[s], prices[s], prices[fetch.BENCHMARK]) for s in u.index}
    d = pd.DataFrame.from_dict(rows, orient="index").join(u[["name", "group", "makes", "note"]])
    newest = d.price_date.max()
    stale = d.price_date < newest - pd.Timedelta(days=10)
    if stale.any():
        raise ValueError(f"stale quotes, fix quote_symbol in universe.csv: {list(d.index[stale])}")
    return d.sort_values("mcap", ascending=False)


def top(d: pd.DataFrame, n: int = TOP) -> pd.DataFrame:
    return d.head(n).copy()


def sector_cash(symbols, years: int = 3) -> dict[str, float]:
    """Aggregate EBITDA, operating cash flow, tax, capex and working capital over the last `years`."""
    facts, _ = fetch.load()
    symbols = [x for x in symbols if len(annual(facts[x], "OperatingCashFlow")) >= years]
    total = lambda item, names: float(sum(annual(facts[x], item).iloc[-years:].sum() for x in names))
    biggest = max(symbols, key=lambda x: total("OperatingCashFlow", [x]))
    rest = [x for x in symbols if x != biggest]
    rise = lambda item: float(sum(last(a := annual(facts[x], item), 0) - (a.iloc[-1 - years] if len(a) > years else 0) for x in symbols))
    return {"tax": total("TaxProvision", symbols),
            "stuck": rise("AccountsReceivable") + rise("Inventory") - rise("AccountsPayable"),
            "ebitda": total("NormalizedEBITDA", symbols), "cash": total("OperatingCashFlow", symbols),
            "capex": -total("CapitalExpenditure", symbols), "biggest": fetch.universe().loc[biggest, "name"],
            "share": total("OperatingCashFlow", symbols) / total("NormalizedEBITDA", symbols),
            "share_without_biggest": total("OperatingCashFlow", rest) / total("NormalizedEBITDA", rest)}


# ------------------------------------------------------------------ scoring
def percentile(s: pd.Series, bigger_is_better: bool) -> pd.Series:
    """0 for the worst company, 100 for the best, evenly spaced. Missing stays missing."""
    r = s.rank(ascending=bigger_is_better)
    return (r - 1) / (s.notna().sum() - 1) * 100


def pillar_scores(d: pd.DataFrame) -> pd.DataFrame:
    """
    Percentile ranks limit the effect of outliers such as a very high P/E. Valuation uses yields
    (profit over price) because a yield ranks loss-making companies last and a P/E does not.
    """
    return pd.DataFrame({p: pd.concat([percentile(d[m], up) for m, up in ms.items()], axis=1).mean(axis=1)
                         for p, ms in PILLARS.items()})


def combine(p: pd.DataFrame, weights: dict[str, float] = WEIGHTS) -> pd.Series:
    """Weighted average. If a pillar has no data its weight goes to the others."""
    w = pd.Series(weights).reindex(p.columns)
    return p.mul(w).sum(axis=1) / p.notna().mul(w).sum(axis=1)


def fragility(p: pd.DataFrame, draws: int = 10_000, seed: int = 5) -> pd.DataFrame:
    """
    Sensitivity of the ranking to the weights. Draws 10,000 random sets of weights (every mix of
    the five dimensions is equally likely) and records how often each company ranks in the top three.
    """
    w = np.random.default_rng(seed).dirichlet(np.ones(p.shape[1]), draws)
    have = p.notna().values.astype(float)
    score = (w @ p.fillna(0).values.T) / (w @ have.T)
    rank = (-score).argsort(axis=1).argsort(axis=1) + 1
    return pd.DataFrame({"top3_share": (rank <= 3).mean(axis=0), "best_rank": np.percentile(rank, 5, axis=0),
                         "worst_rank": np.percentile(rank, 95, axis=0)}, index=p.index)


def screen(group: str = "ems") -> pd.DataFrame:
    d = top(build(group))
    p = pillar_scores(d)
    d = d.join(p).join(fragility(p))
    d["score"] = combine(p)
    d["rank"] = d.score.rank(ascending=False).astype(int)
    for label, test in GATES.items():
        d[label] = test(d).fillna(False).astype(bool)
    d["gates_passed"] = d[list(GATES)].sum(axis=1)
    return d.sort_values("score", ascending=False)
