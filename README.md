# Zippto Night Owl — Late-Night Delivery Analytics

**End-to-end Data Analytics Portfolio Project | Suhas Gaikwad**

Python · Pandas · PostgreSQL · SQL · Power BI · DAX · A/B testing

## Project overview

Zippto Night Owl is a 16-week analytical case study evaluating whether late-night delivery should be expanded, optimized or reconsidered. It examines order demand, service quality, customer repeat behaviour, contribution economics and a free-delivery experiment across Bengaluru, Mumbai, Gurugram and Hyderabad.

**Business objective:** Help the CFO make an evidence-based decision on night-delivery expansion.

![Zippto Night Owl CFO Dashboard](Dashboard/Zippto_Night_Owl_Dashboard.png)

## Key findings

| Indicator | Result |
|---|---:|
| Raw order records | 340,249 |
| Cleaned delivered orders (16 weeks) | 316,981 |
| Delivered orders since launch | 173,726 |
| Night delivered orders | 29,343 |
| Night order share | 16.89% |
| Net GMV since launch | ₹9.51 crore |
| Highest refund-adjusted city GMV | Bengaluru (₹3.21 crore, previously reported) |
| Night repeat customer rate | 85.72% |
| Free-delivery order-frequency lift | +14.85% |

### Day versus night since launch

| Metric | Day | Night |
|---|---:|---:|
| Delivered orders | 144,383 | 29,343 |
| Average order value | ₹575.30 | ₹475.08 |
| On-time delivery | 66.58% | 80.31% |
| Refunded GMV / delivered GMV | 1.66% | 3.71% |
| Modeled contribution per order* | ₹97.17 | −₹22.78 |
| Modeled total contribution* | ₹140.30 lakh | −₹6.68 lakh |

*Contribution results are from the earlier SQL cost model. Confirm the source cost sheet, refund treatment, store operating dates and final calculation before external publication. Contribution is not corporate net profit.*

Night delivery has a 13.73 percentage-point higher on-time rate and a 17.42% lower average order value. Its refund-GMV rate is also higher. Strong repeat behaviour alone does not establish profitable demand.

## Free-delivery experiment

| Group | Assigned users | Night orders | Night orders per assigned user |
|---|---:|---:|---:|
| Control | 20,902 | 13,589 | 0.6501 |
| Free delivery | 21,098 | 15,754 | 0.7467 |

- Relative order-frequency lift: **+14.85%**, including assigned users with zero orders.
- Previously reported Welch t-test: p ≈ 1.66 × 10⁻¹⁰.
- Previously reported 95% confidence interval for the absolute difference: 0.0670–0.1262 orders per assigned user.
- Weekly lift decreased from +36.57% in week 1 to −0.03% in week 8.
- Frequency lift does not establish incremental profitability; compare promotional costs and contribution before scaling.

## Methodology

1. Profile raw data and investigate duplicate order IDs.
2. Exclude test orders, standardize city labels, normalize timestamps to IST and validate relationships.
3. Import cleaned tables into PostgreSQL and answer business questions with SQL.
4. Compare experiment groups and review weekly effects; create a short historical night-demand baseline forecast.
5. Build Power BI KPIs, city and day/night charts, slicers, and experiment visuals.
6. Communicate findings, limitations and actionable recommendations.

### Data quality audit

| Check | Result |
|---|---:|
| Raw rows | 340,249 |
| Test rows excluded | 917 |
| Duplicate rows removed | 3,685 |
| Final cleaned rows | 335,647 |
| Final duplicate order IDs | 0 |
| Timestamp rows explicitly UTC-stamped | 102,224 |
| Timestamp conversion failures | 0 |

## Project structure

Recommended local structure (raw data and Power BI model stay private by default):

```text
Zippto Project/
├── data/
│   ├── raw/
│   └── cleaned/
├── Python/
│   ├── 01_data_profiling.py
│   ├── 02_advanced_profiling.py
│   ├── 03_duplicate_investigation.py
│   ├── 04_clean_data.py
│   └── 06_utc_timestamp_check.py
├── SQL/
├── outputs/
├── Dashboard/
│   ├── Zippto_Night_Owl_Dashboard.pbix
│   ├── Zippto_Night_Owl_Dashboard.pdf
│   └── Zippto_Night_Owl_Dashboard.png
├── Reports/
│   └── Zippto_Night_Owl_CFO_Report.pdf
├── README.md
├── requirements.txt
└── .gitignore
```

## Reproduce the analysis (Windows)

Prerequisites: Python, PostgreSQL, pgAdmin 4, Power BI Desktop and the authorized dataset.

From the project root in PowerShell:

```powershell
py -m venv .venv
& ".\.venv\Scripts\python.exe" -m pip install -r requirements.txt
& ".\.venv\Scripts\python.exe" ".\Python\01_data_profiling.py"
& ".\.venv\Scripts\python.exe" ".\Python\02_advanced_profiling.py"
& ".\.venv\Scripts\python.exe" ".\Python\03_duplicate_investigation.py"
& ".\.venv\Scripts\python.exe" ".\Python\04_clean_data.py"
& ".\.venv\Scripts\python.exe" ".\Python\06_utc_timestamp_check.py"
```

Use your existing virtual environment if already configured. The supplied requirements are a starter list, not an exact verified environment lock.

- Place the authorized source dataset in `data/raw/`.
- Create/import cleaned tables in PostgreSQL database `zippto_night_owl` using pgAdmin and your existing SQL scripts. Keep passwords local.
- Execute the Q1–Q12 queries in `SQL/`; use Python for the raw UTC timestamp audit (Q11).
- Open the local PBIX and refresh sources. Update the PostgreSQL host and any CSV paths if necessary.
- Review dashboard totals with slicers reset and compare them against the SQL benchmarks.

## CFO recommendation

Optimize night-store utilization and rider economics before expanding the night service. Prioritize loss reduction in Hyderabad and Gurugram, investigate night refunds, and test targeted promotions against incremental contribution rather than volume alone.

## Definitions and limitations

- Night: 00:00 inclusive to 04:00 exclusive IST. Day: other hours.
- Since launch: on or after 28 September 2026 IST. Full-period and raw-data figures are separately labelled.
- Delivered orders exclude cancellations and refunds. Net GMV includes separate negative refund rows; delivered GMV does not.
- Refund-GMV rate assigns refund rows to their own recorded hour band, not necessarily the original delivery hour.
- Earlier contribution figures use a modeled set of costs and need reconciliation with the source cost sheet and final SQL. Fixed cost covers enabled store-nights, including zero-order nights, under the modeled calendar.
- Experiment statistics and city rankings are previously reported results; the final PBIX has not been independently refreshed or audited for this release.
- Do not publish row-level data, private database credentials, or PBIX files without permission.

## Deliverables

- [CFO report (PDF)](Reports/Zippto_Night_Owl_CFO_Report.pdf)
- [Power BI dashboard screenshot](Dashboard/Zippto_Night_Owl_Dashboard.png)
- Python analysis scripts and PostgreSQL queries

## Author

**Suhas Gaikwad** — Aspiring Data Analyst

This portfolio project demonstrates data cleaning, SQL, applied statistical analysis, business intelligence and executive communication.
