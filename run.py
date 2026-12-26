"""
run.py: runs the screen and writes the Excel workbook, the CSVs and the data for the project page.

    python run.py              use the saved snapshot in data/
    python run.py --refresh    download a fresh one from Yahoo Finance first
"""
import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
from openpyxl import Workbook
from openpyxl.formatting.rule import DataBarRule, FormulaRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter as col

import fetch
import screen as s

HERE = Path(__file__).parent
COLUMNS = [  # key, heading, number format
    ("mcap", "Market cap, ₹ cr", "#,##0"), ("sales", "Sales, ₹ cr", "#,##0"), ("ebitda", "EBITDA, ₹ cr", "#,##0"),
    ("ebitda_margin", "EBITDA margin", "0.0%"), ("sales_cagr", "Sales growth a year, 3y", "0.0%"),
    ("ebitda_cagr", "EBITDA growth a year, 3y", "0.0%"), ("roce", "ROCE", "0.0%"),
    ("cash_conversion", "OCF / EBITDA, 3y", "0%"), ("working_capital_days", "Working capital, days", "0"),
    ("net_debt_to_ebitda", "Net debt / EBITDA", "0.0x"), ("pe", "P/E", "0.0x"), ("ev_ebitda", "EV / EBITDA", "0.0x"),
    ("return_12_1", "12-month return excl. latest month", "0.0%"), ("return_6m", "6-month return", "0.0%"),
    ("volatility", "Annual volatility", "0%"), ("beta", "Beta to Nifty 50", "0.00"), ("drawdown", "Maximum drawdown, 3y", "0%"),
    ("traded_cr", "Traded value a day, ₹ cr", "#,##0.0"),
]
TEAL, GOLD, PALE = "00545E", "F0B13A", "E6F0F0"


def workbook(d: pd.DataFrame, as_of: str) -> Workbook:
    wb = Workbook()
    head = dict(font=Font(name="Calibri", bold=True, color="FFFFFF"), fill=PatternFill("solid", fgColor=TEAL),
                alignment=Alignment(wrap_text=True, vertical="center"))
    line = Border(bottom=Side(style="thin", color="C8D8D8"))

    def heading(ws, row, labels):
        for c, text in enumerate(labels, 1):
            cell = ws.cell(row, c, text)
            for k, v in head.items():
                setattr(cell, k, v)
        ws.row_dimensions[row].height = 46

    # ---- score sheet: weights are inputs, everything else is a live formula
    ws = wb.active
    ws.title = "Score"
    ws["A1"] = "Indian EMS Equity Screen"
    ws["A1"].font = Font(name="Calibri", size=16, bold=True, color=TEAL)
    ws["A2"] = f"Yahoo Finance data to {as_of}. 15 largest companies in a defined universe of 17. Changing the yellow weights recalculates the scores and ranks. Each dimension is a percentile rank from 0 (lowest) to 100 (highest)."
    names = list(s.PILLARS)
    ws["B4"] = "Weights"
    ws["B4"].font = Font(name="Calibri", bold=True)
    for k, p in enumerate(names):
        c = ws.cell(4, 3 + k, s.WEIGHTS[p])
        c.fill, c.font, c.number_format = PatternFill("solid", fgColor="FFF2B3"), Font(name="Calibri", bold=True, color="0000FF"), "0%"
    heading(ws, 5, ["Rank", "Company", *names, "Score", "Filters passed, of 5", "Share of simulations ranked in top 3"])
    first, final = 6, 5 + len(d)
    a, z = col(3), col(2 + len(names))
    sc = col(3 + len(names))
    for r, (_, row) in enumerate(d.iterrows(), first):
        ws.cell(r, 1, f"=RANK({sc}{r},{sc}${first}:{sc}${final})").alignment = Alignment(horizontal="center")
        ws.cell(r, 2, row["name"]).font = Font(name="Calibri", bold=True)
        for k, p in enumerate(names):
            c = ws.cell(r, 3 + k, None if pd.isna(row[p]) else round(float(row[p]), 2))
            c.number_format = "0"
        c = ws.cell(r, 3 + len(names), f"=SUMPRODUCT({a}$4:{z}$4,{a}{r}:{z}{r})/SUMPRODUCT({a}$4:{z}$4,--ISNUMBER({a}{r}:{z}{r}))")
        c.number_format, c.font = "0.0", Font(name="Calibri", bold=True)
        ws.cell(r, 4 + len(names), int(row.gates_passed))
        ws.cell(r, 5 + len(names), float(row.top3_share)).number_format = "0%"
        for k in range(1, 6 + len(names)):
            ws.cell(r, k).border = line
    ws.conditional_formatting.add(f"{a}{first}:{z}{final}", DataBarRule("num", 0, "num", 100, color=GOLD))
    for k, wd in enumerate([7, 20, *[13] * len(names), 10, 10, 15], 1):
        ws.column_dimensions[col(k)].width = wd
    ws.freeze_panes = "C6"

    # ---- metrics
    ws = wb.create_sheet("Metrics")
    heading(ws, 1, ["Company", "Main products", "Period of figures", *[h for _, h, _ in COLUMNS]])
    for r, (_, row) in enumerate(d.sort_values("mcap", ascending=False).iterrows(), 2):
        ws.cell(r, 1, row["name"]).font = Font(name="Calibri", bold=True)
        ws.cell(r, 2, row.makes)
        ws.cell(r, 3, row.basis)
        for k, (key, _, fmt) in enumerate(COLUMNS, 4):
            v = row[key]
            c = ws.cell(r, k, "n/a" if pd.isna(v) else float(v))
            c.number_format = fmt.replace("x", '"x"')
            if pd.isna(v):
                c.alignment, c.font = Alignment(horizontal="right"), Font(name="Calibri", color="999999")
        for k in range(1, 4 + len(COLUMNS)):
            ws.cell(r, k).border = line
    for k, wd in enumerate([18, 48, 15, *[13] * len(COLUMNS)], 1):
        ws.column_dimensions[col(k)].width = wd
    ws.freeze_panes = "B2"

    # ---- filters
    ws = wb.create_sheet("Filters")
    heading(ws, 1, ["Company", *s.GATES])
    for r, (_, row) in enumerate(d.iterrows(), 2):
        ws.cell(r, 1, row["name"]).font = Font(name="Calibri", bold=True)
        for k, g in enumerate(s.GATES, 2):
            ws.cell(r, k, "yes" if row[g] else "no").alignment = Alignment(horizontal="center")
    rng = f"B2:{col(1 + len(s.GATES))}{1 + len(d)}"
    ws.conditional_formatting.add(rng, FormulaRule(formula=['B2="yes"'], fill=PatternFill("solid", bgColor="CDE8C9")))
    ws.conditional_formatting.add(rng, FormulaRule(formula=['B2="no"'], fill=PatternFill("solid", bgColor="F6CFC6")))
    ws.column_dimensions["A"].width = 20
    for k in range(2, 2 + len(s.GATES)):
        ws.column_dimensions[col(k)].width = 20
    ws.freeze_panes = "B2"

    # ---- notes
    ws = wb.create_sheet("Notes")
    notes = ["Universe: 17 listed companies whose main business is electronics manufacturing for other brands. The list was compiled for this project and is not comprehensive. See data/universe.csv and data/excluded.csv.",
             "Sales, EBITDA and profit cover the last twelve months where Yahoo Finance reports them, otherwise the last full year.",
             "Enterprise value = market cap + debt - cash + minority interest, calculated here because the reported field can be out of date.",
             "ROCE = normalised EBIT / average of the last two years' equity, minority interest and debt.",
             "OCF / EBITDA = three years of operating cash flow / three years of normalised EBITDA.",
             "Valuation is ranked on earnings yield and EBITDA yield, so loss-making companies rank last.",
             "With 15 companies, one place in a percentile rank is about seven points, so small differences in score are not meaningful. Scoring weights and filter thresholds are subjective.",
             "Student project for learning. A high score is not a buy recommendation."]
    for r, t in enumerate(notes, 1):
        ws.cell(r, 1, t).alignment = Alignment(wrap_text=True, vertical="top")
    ws.column_dimensions["A"].width = 110
    for sheet in wb:
        sheet.sheet_view.showGridLines = False
        sheet.page_setup.orientation, sheet.page_setup.fitToWidth, sheet.page_setup.fitToHeight = "landscape", 1, 0
        sheet.sheet_properties.pageSetUpPr.fitToPage = True
    wb.properties.creator, wb.properties.title = "Aryaman Gurha", "Indian EMS Equity Screen"
    return wb


def for_page(d: pd.DataFrame) -> list[dict]:
    keys = [k for k, *_ in COLUMNS] + ["name", "makes", "basis", "note", "ev", "yahoo_ev", "top3_share", "best_rank", "worst_rank"]
    clean = lambda v: None if isinstance(v, float) and not np.isfinite(v) else round(v, 5) if isinstance(v, float) else v
    rows = []
    for _, r in d.iterrows():
        row = {k: clean(float(r[k]) if isinstance(r[k], (np.floating, float)) else r[k]) for k in keys}
        row["pillars"] = [clean(float(r[p])) for p in s.PILLARS]
        row["gates"] = [bool(r[g]) for g in s.GATES]
        rows.append(row)
    return rows


def main():
    out = HERE / "results"
    out.mkdir(exist_ok=True)
    d = s.screen("ems")
    wide = s.screen("all")
    as_of = f"{d.price_date.max():%d %B %Y}"

    numbers = d.select_dtypes("number").columns
    d.assign(**d[numbers].round(6)).rename_axis("symbol").drop(columns=["group", "note"]).to_csv(out / "screen.csv", encoding="utf-8-sig")
    totals = {g: s.sector_cash(t.index) for g, t in (("ems", d), ("all", wide))}
    (out / "sector_cash.json").write_text(json.dumps(totals["ems"], indent=2))
    workbook(d, as_of).save(out / "india_ems_screen.xlsx")
    gap = d.assign(difference=d.ev / d.yahoo_ev - 1)[["name", "ev", "yahoo_ev", "difference"]].dropna()
    gap = gap.reindex(gap.difference.abs().sort_values(ascending=False).index)
    gap.round(6).to_csv(out / "vendor_check.csv")

    page = {"asOf": as_of, "pillars": list(s.PILLARS), "weights": list(s.WEIGHTS.values()), "gates": list(s.GATES),
            "sector": totals,
            "ems": for_page(d), "all": for_page(wide)}
    (HERE / "docs" / "data.js").write_text("const DATA = " + json.dumps(page, ensure_ascii=False, separators=(",", ":")) + ";\n", encoding="utf-8")

    print(f"{as_of}\n")
    print(d[["name", "mcap", "score", "gates_passed", "top3_share"]].round(2).to_string(index=False))
    print("\nLargest differences between the reported and the calculated enterprise value")
    print(gap.head(4).round(3).to_string(index=False))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--refresh", action="store_true")
    if p.parse_args().refresh:
        fetch.save(*fetch.download())
    main()
