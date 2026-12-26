<a href="https://aryamangurha.github.io/india-ems-equity-screen/"><img src="assets/banner.svg" alt="Indian EMS Equity Screen" width="100%"></a>

# Indian EMS Equity Screen

A fundamental screen of the 15 largest companies in a defined universe of 17 listed Indian electronics manufacturing services (EMS) companies, built with Python and Yahoo Finance data.

**[Project demonstration](https://aryamangurha.github.io/india-ems-equity-screen/)** with adjustable scoring weights and company data.

![Ranking under different scoring weights](assets/demo.gif)

## Objective

EMS companies assemble electronics such as phones, air conditioners, automotive circuit boards and avionics for other brands. The project ranks listed Indian EMS companies on fundamentals, applies minimum financial and liquidity criteria, and tests how far the ranking depends on the chosen weights.

The output is a shortlist for further research. A high score is not a buy recommendation.

## Methodology

**Universe.** [`data/universe.csv`](data/universe.csv) lists 17 companies whose main business is electronics manufacturing for other brands. [`data/excluded.csv`](data/excluded.csv) lists companies that were considered and left out, with reasons. The 15 largest by market capitalisation are scored. The list was compiled for this project and is not a complete list of Indian EMS companies.

**Data.** Annual statements, trailing twelve-month figures, quotes and three years of daily prices from Yahoo Finance. The snapshot is dated 24 December 2026.

**Ratios.** Ratios are calculated from statement lines and the current price. Enterprise value is market capitalisation plus debt and minority interest, less cash.

**Scoring.** Each metric is converted to a percentile rank from 0 to 100 within the group, which limits the effect of outliers.

| Dimension | Weight | Metrics |
|---|---:|---|
| Growth | 25% | Three-year compound growth in sales and EBITDA |
| Returns | 25% | Return on capital employed, EBITDA margin |
| Cash generation | 20% | Operating cash flow to EBITDA over three years, working capital days, net debt to EBITDA |
| Valuation | 20% | Earnings yield, EBITDA to enterprise value |
| Momentum | 10% | 12-month return excluding the latest month, six-month return |

**Filters.** Five pass/fail criteria: traded value of at least ₹5 crore a day, positive EBITDA, net debt below three times EBITDA, operating cash flow of at least 50% of EBITDA over three years, and at least one year of price history.

**Sensitivity.** The ranking is recalculated with 10,000 random sets of weights, and the share of simulations in which each company ranks in the top three is recorded.

## Results

| Rank | Company | Market cap, ₹ crore | Score | Filters passed, of 5 | P/E | Sales growth a year, 3 years | Operating cash flow / EBITDA, 3 years | Top 3 in random-weight simulations |
|---:|---|---:|---:|---:|---:|---:|---:|---:|
| 1 | Panache | 1,440 | 72.6 | 3 | 57.2 | 30% | −32% | 91% |
| 2 | Dixon | 75,754 | 72.2 | 5 | 48.8 | 59% | 85% | 57% |
| 3 | Syrma SGS | 32,419 | 64.3 | 4 | 76.9 | 33% | 31% | 51% |
| 4 | Vinyas | 1,929 | 62.8 | 2 | 62.5 | 30% | −38% | 36% |
| 5 | Kaynes | 18,211 | 61.7 | 3 | 65.3 | 48% | −39% | 14% |
| 6 | Virtuoso | 1,690 | 59.9 | 2 | 70.3 | 31% | 46% | 6% |
| 7 | Centum | 7,888 | 56.1 | 5 | 73.6 | 2% | 71% | 24% |
| 8 | IKIO | 1,288 | 55.5 | 4 | 26.6 | 18% | 18% | 19% |
| 9 | PG Electroplast | 15,465 | 50.4 | 4 | 71.4 | 34% | 16% | 0% |
| 10 | Avalon | 15,892 | 47.6 | 4 | 107.0 | 19% | 28% | 0% |
| 11 | Amber | 22,385 | 46.8 | 4 | 459.2 | 21% | 84% | 0% |
| 12 | Optiemus | 6,481 | 36.2 | 3 | 84.3 | 15% | 4% | 0% |
| 13 | Cyient DLM | 7,392 | 34.8 | 4 | 88.0 | 15% | −18% | 1% |
| 14 | EPACK Durable | 1,315 | 25.0 | 3 | n/a (loss) | 7% | 36% | 0% |
| 15 | DCX Systems | 1,632 | 1.9 | 3 | n/a (loss) | −16% | −133% | 0% |

1 crore = 10 million.

- **Cash conversion.** Aggregate operating cash flow over three years was 42.6% of EBITDA (₹5,549 crore of ₹13,016 crore). Excluding Dixon, the largest contributor, it was 22.9%.
- **Filters.** Dixon and Centum are the only companies that pass all five filters.
- **Highest score.** Panache ranks first but passes three of the five filters. About ₹1.5 crore of its shares trade each day and its three-year operating cash flow was negative.
- **Data check.** Yahoo Finance reported an enterprise value of ₹64,596 crore for Dixon, against ₹77,104 crore when calculated from its components.

## Tools

Python, pandas, NumPy, yfinance, openpyxl, Excel and pytest. The demonstration page uses JavaScript, HTML and CSS.

## Limitations

- The universe is defined by judgement and does not cover every Indian EMS company.
- Scoring weights and filter thresholds are subjective choices.
- Yahoo Finance data can contain gaps and inconsistencies, especially for small companies. A filter with missing data counts as failed. Vinyas has less than one year of prices under its active ticker, and prices for Virtuoso come from its BSE listing.
- With 15 companies, one place in a percentile rank is about seven points, so small differences in score are not meaningful.
- Percentile ranks compare companies with each other and do not show whether the group is attractively valued.
- The screen is a single snapshot and has not been tested as an investment strategy.

## Reproducibility

```bash
pip install -r requirements.txt
python run.py              # run the screen on the saved snapshot
python run.py --refresh    # download new data from Yahoo Finance first
pytest
```

| Path | Contents |
|---|---|
| `fetch.py` | Downloads statements, quotes and prices with yfinance |
| `screen.py` | Ratios, scoring, filters and sensitivity analysis |
| `run.py` | Runs the screen and writes the outputs |
| `data/` | Universe, exclusions and the saved Yahoo Finance snapshot |
| `results/` | CSV and JSON outputs, and [`india_ems_screen.xlsx`](results/india_ems_screen.xlsx) with adjustable weights |
| `docs/` | Demonstration page |

## Licence

Code is released under the [MIT Licence](LICENSE). The fonts in `docs/fonts` are used under the [SIL Open Font License](docs/fonts/OFL.txt). Data are from Yahoo Finance. Student project for learning. Not investment advice.
