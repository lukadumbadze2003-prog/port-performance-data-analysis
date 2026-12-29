# Black Sea Port Performance Analysis

A maritime operations analytics project using Python, pandas, SQL and Matplotlib to investigate vessel waiting time, port turnaround, schedule reliability and cargo handling productivity.

> **Important:** All 1,800 port-call records are synthetic and generated with a fixed random seed. Real port names are used only as illustrative scenario labels. The results are not actual port statistics, rankings or performance claims.

## Project overview

| Scope | Details |
|---|---|
| Period | 2024–2025 (based on arrival year) |
| Scenario ports | Batumi, Poti, Constanta, Varna, Burgas |
| Vessel categories | Container, general cargo, dry bulk, tanker |
| Dataset | 1,800 simulated vessel calls |
| Tools | Python, pandas, NumPy, Matplotlib, SQLite, GitHub Actions |

### Business questions

- How does pre-berth waiting time vary by port and across months?
- Is average turnaround improving year over year?
- Which delay categories account for the most long-wait calls in the simulation?
- How reliably are planned berth times met?
- What is the cargo handling rate for different vessel categories?

## Executive summary

The following results are calculated from the **synthetic** dataset.

| KPI | 2024 | 2025 | Change |
|---|---:|---:|---:|
| Vessel calls | 928 | 872 | −6.0% |
| Mean waiting time | 6.64 h | 5.58 h | −16.0% |
| 90th percentile waiting time | 13.37 h | 11.43 h | −14.5% |
| Mean turnaround time | 33.53 h | 31.58 h | −5.8% |
| On-time berthing rate | 36.4% | 43.8% | +7.4 pp |
| Long-wait rate | 44.7% | 35.6% | −9.2 pp |

**Interpretation:** In this scenario, improvement in mean turnaround coincides with reduced pre-berth waiting and shorter service time. The 90th percentile remains above 11 hours in 2025, so an average alone would conceal meaningful tail delays. Berth congestion accounts for 349 of 725 calls with waiting longer than six hours (48.1%).

The generator intentionally introduces seasonal effects and a 2025 improvement factor. These patterns demonstrate an analytical workflow rather than independent econometric evidence.

### 1. Port waiting time

![Grouped bar chart comparing mean pre-berth waiting hours by scenario port and year](outputs/port_wait_comparison.png)

### 2. Monthly trend and tail delays

![Monthly mean and 90th-percentile waiting hours](outputs/monthly_wait_trend.png)

### 3. Turnaround components

![Stacked bar chart separating waiting from berth service hours](outputs/turnaround_breakdown.png)

### 4. Delay causes

![Reported causes among calls waiting more than six hours](outputs/delay_causes.png)

## KPI definitions

| Metric | Calculation |
|---|---|
| Pre-berth waiting time | Actual berth timestamp − arrival timestamp |
| Berth service time | Departure timestamp − actual berth timestamp |
| Vessel turnaround time | Departure timestamp − arrival timestamp |
| On-time berthing rate | Share of calls berthing no more than 2 hours after planned berth time (early berthing is counted as on time) |
| Long-wait rate | Share of calls waiting strictly more than 6 hours after arrival |
| P90 waiting time | 90th percentile of call-level waiting hours |
| Cargo handling productivity | Total cargo volume ÷ total berth service hours within each compatible cargo unit and vessel type |

The berth timing thresholds are project assumptions, not international standards. Port turnaround here is measured from recorded arrival to departure, not pilot boarding or port-limits definitions used in other datasets. TEU and tonnes are always reported separately. Port or annual averages are calculated across individual calls rather than averaging subgroup averages.

## Repository structure

```text
port-performance-data-analysis/
├── data/
│   ├── README.md
│   └── port_calls.csv
├── src/
│   ├── generate_data.py
│   └── analyze.py
├── sql/
│   └── port_performance.sql
├── tests/
│   └── test_analysis.py
├── outputs/
│   ├── annual_kpis.csv
│   ├── port_kpis.csv
│   ├── monthly_kpis.csv
│   ├── vessel_kpis.csv
│   ├── cargo_kpis.csv
│   ├── delay_causes.csv
│   ├── port_calls.sqlite
│   └── *.png
├── port_performance.ipynb
├── requirements.txt
└── README.md
```

## Reproduce the analysis

From the repository root, using Python 3.10 or newer:

```bash
python -m venv .venv
# Linux / macOS
source .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements.txt

python src/generate_data.py --n 1800 --seed 42
python src/analyze.py
python -m unittest discover -s tests -v
```

The analysis validates record completeness, unique call IDs, timestamp ordering and compatible cargo units before deriving KPIs. It exports six CSV summaries, four charts and a SQLite database. The checked-in dataset and outputs allow analysis without running the code.

Run the example SQL queries with SQLite:

```bash
sqlite3 -header -column outputs/port_calls.sqlite < sql/port_performance.sql
```

Or open `port_performance.ipynb` in Jupyter to explore the computed results interactively (install Jupyter separately if needed).

## Operational implications

If similar patterns appeared in verified operational data, useful follow-up analyses would include berth scheduling, weather downtime, vessel arrival coordination and documentation readiness. Prioritize the long-wait tail as well as the mean; avoid treating delay labels as proof of causality.

## Limitations and next steps

- The data does not measure real vessel traffic, terminal capacity, congestion or port performance.
- Differences in vessel size, cargo composition, terminal configuration and call purpose can affect comparisons.
- Actual berth occupancy cannot be inferred without berth-level capacity and availability data.
- The planned berth timestamp is a fixed two-hour offset from arrival in this simulation. A real dataset needs actual schedule data.
- The records contain calls arriving during the study years; a voyage that departs after year-end is assigned to its arrival year.
- Replace the synthetic dataset with authorized AIS, terminal or port-authority records before using these KPIs for operational decisions.
- Future work: normalize by vessel size, measure berth occupancy, model causes of delay and build an operational dashboard.
