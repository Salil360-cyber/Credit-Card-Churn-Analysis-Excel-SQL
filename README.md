# Credit Card Customer Churn Analysis (Excel + SQL)

Which credit card customers close their account, what do they do differently before they leave, and can a simple set of rules
find the ones who are about to go? This project answers that on 10,127 real (anonymised) bank customers, using Excel for the
dashboard and PostgreSQL for the queries.

![Overview](docs/churn_overview.png)

> **How this was built:** with AI assistance. AI tools (such as Claude, ChatGPT or Gemini) helped with the code, formulas, data and documentation. Author: Salil Gokhale.

## Key findings

All numbers below are the same in Excel, SQL and Python (checked against each other).

| # | Finding | Numbers |
|---|---|---|
| 1 | Overall churn | 1,627 of 10,127 customers closed their card = **16.07%** |
| 2 | Card type is not the story | Blue is 93.2% of customers and churns at 16.1%, the same as the overall rate. Platinum (25.0%) and Gold (18.1%) look higher, but they are only 20 and 116 customers |
| 3 | Low activity is the strongest signal | Customers with 55 or fewer transactions in 12 months are **34.9% of customers but 80.8% of all churners**. Churn is 48.4% at 41-50 transactions and 4.2% at 71-80 |
| 4 | A drop in activity | If transactions in Q4 were below 0.4x of Q1, churn is 60%. At 0.7x or higher it is 7-8% |
| 5 | Balance and contact | Zero revolving balance: 36.2% churn (vs 9.6%). Customers who contacted the bank 5 times: 33.5%; all 54 who contacted it 6 times churned |
| 6 | Who does not matter much | Income (13.5% to 17.3%), age (9.9% to 16.7%) and education show small differences compared with behaviour |
| 7 | A simple risk score works | The **High tier is 18.6% of customers and holds 69.5% of churners**, with a 60.0% churn rate (3.7x the average). On a 30% test group: 60.3% precision, 70.0% recall. Top 10% of customers by score hold 47.5% of churners. AUC 0.89 (test 0.90) |
| 8 | Retention list | **754 Active customers** are in the High tier: 8.9% of Active customers but only 3.4% of Active 12-month spend, because customers who leave are mostly low-activity ones |

What I would suggest to a retention team: start with the 754-customer list, and contact customers whose transactions fell by more
than half, before looking at card type or income. A call script or offer for the zero-balance group (they use the card but pay
it off every month) is a second idea to test. The data cannot say which offer would work.

## What is in this repository

```
Credit_Card_Churn_Analysis.xlsx   Excel workbook: dashboard with filters, analysis sheets, risk rules, data quality log
sql/                              8 PostgreSQL files (schema, load, quality checks, exploration, window functions, scoring, validation, export)
scripts/                          clean_data.py, build_workbook.py, validate_score.py, make_chart.py, run_all.sh
data/                             BankChurners_raw.csv (as downloaded), cleaned_data.csv, cleaning_log.json
results/                          retention_target_list.csv, risk_score_validation.txt and CSV files written by SQL
docs/                             churn_overview.png, powerbi_guide.md
```

### Excel workbook

| Sheet | What it shows |
|---|---|
| Dashboard | 6 KPI cards controlled by three drop-down filters (card, income, age group), live insight sentences, 4 charts |
| Risk_Rules | Every threshold and point value as an input cell. Change one and the whole workbook updates |
| Segments | Churn by card, income, age, spend tier, gender, education |
| Behaviour_Drivers | Churn by transactions, Q4 vs Q1 change, contacts, inactive months, products, balance |
| Risk_Summary | Tier results on all / train / test customers, precision, recall, lift, retention totals |
| Retention_Targets | The 754 Active High-tier customers, largest spend first |
| Data_Quality_Log | 12 checks on the raw file, mostly live formulas |
| Customer_Data | Cleaned data with formula columns: Age_Group, Spend_Tier, Risk_Score, Risk_Tier, Churn_Flag |
| Raw_Data | The downloaded file, untouched |

51,069 formulas, 0 errors after recalculation. Every analysis number is a formula (`COUNTIFS`, `SUMIFS`, `AVERAGEIFS`, `SUMPRODUCT`);
only the cleaning steps and the retention list export come from Python.

### SQL (PostgreSQL 14+)

| File | Content |
|---|---|
| 01_schema.sql | Tables with `PRIMARY KEY` and `CHECK` constraints |
| 02_load_data.sql | `\copy` the cleaned CSV and fill the `customers` table |
| 03_data_quality_checks.sql | 10 checks, each returns PASS or FAIL |
| 04_exploration.sql | 15 business questions: `GROUP BY`, `CASE`, `HAVING`, `FILTER`, subqueries |
| 05_advanced_analysis.sql | `NTILE`, `ROW_NUMBER`, `RANK` / `DENSE_RANK`, `LAG`, running `SUM() OVER`, `AVG() OVER (PARTITION BY)`, `PERCENT_RANK`, CTEs |
| 06_risk_scoring.sql | Rule table (`risk_params`), views `v_customer_features`, `v_risk_scorecard`, `v_retention_targets`. Each score comes with the reasons in words |
| 07_validation.sql | Tier table (all / train / test), precision and recall, decile gains table, SQL-vs-Python comparison (0 mismatches) |
| 08_export_results.sql | Writes CSV files to `results/` |

## How to run

**Excel:** open `Credit_Card_Churn_Analysis.xlsx` (Excel 2016 or newer). Use the yellow drop-downs on the Dashboard.

**Rebuild everything from the raw file:**
```bash
pip install -r requirements.txt
python scripts/clean_data.py        # cleaning + risk score + retention list
python scripts/build_workbook.py    # Excel workbook
python scripts/validate_score.py    # AUC
python scripts/make_chart.py        # docs/churn_overview.png
```

**SQL:** needs PostgreSQL and `psql`. From the repository root:
```bash
bash scripts/run_all.sh             # creates database cc_churn_analysis and runs files 01 to 08
```
Set `PGHOST`, `PGPORT`, `PGUSER`, `PGPASSWORD` if your server is not the default. In pgAdmin, open each file in the Query Tool;
for file 02, import `data/cleaned_data.csv` into `stg_cleaned` with right-click -> Import/Export, then run the `INSERT`.

**Power BI:** see `docs/powerbi_guide.md`. The report file is not included, the guide lists the DAX measures with expected values.

## Method

**Cleaning.** The file has no duplicates, no blank cells and no impossible values (checks in Data_Quality_Log and SQL file 03).
Two columns named `Naive_Bayes_Classifier...` were removed: they are model predictions added by the dataset publisher, and
using them would leak the answer. `Attrition_Flag` was relabelled Churned / Active. Missing income (1,112), education (1,519) and
marital status (749) are stored as the text "Unknown" in the source; I kept them as their own group instead of guessing.

**Risk score (0-100).** Six rules, each adds points: few transactions (30 or 10), transactions dropped from Q1 to Q4 (25 or 10),
no revolving balance (15), few products (10 or 4), many contacts with the bank (15 or 8), several inactive months (5).
High is 50 or more, Medium 30-49, Low below 30. The thresholds come from the churn rates in the Behaviour_Drivers tables.

**Check.** 30% of customers (random, fixed seed 7) were kept as a test group. Results on the test group match the rest:

| Group | High tier churn | Share of churners in High | AUC |
|---|---|---|---|
| All (10,127) | 60.0% | 69.5% | 0.891 |
| Train (7,078) | 59.8% | 69.3% | 0.889 |
| Test (3,049) | 60.3% | 70.0% | 0.897 |

For comparison, ranking customers by "fewer transactions = riskier" alone gives a test AUC of 0.797, so the other five rules add something.

## Limits (read before using the numbers)

- **One snapshot, no dates.** The data shows who looks like a churner. It cannot show who will churn next month, and falling activity may be
  a result of a customer leaving, not only an early warning.
- **The test group is a sanity check, not a blind test.** I looked at churn rates across the whole file before choosing thresholds, then
  checked on the 30% group.
- **Rules, not a trained model.** A machine learning model would likely score higher. The point here is rules that a business team can read and change.
- **Small groups.** Platinum (20 customers), Gold (116) and the Doctorate group (451) have unstable rates.
- **No currency, cost or revenue.** `Total_Trans_Amt` is the amount customers spent on the card, not what the bank earned. "Spend at risk"
  is therefore only a rough size.
- **Not American Express data.** It is a public dataset from a bank, the 10,127 customers are anonymised.

## Data source

"Credit Card customers" (BankChurners.csv) by Sakshi Goyal, [Kaggle](https://www.kaggle.com/datasets/sakshigoyal7/credit-card-customers).
A copy is on [Zenodo](https://zenodo.org/record/4322342). The raw file in `data/` is unchanged. Check the licence on the Kaggle page before
reusing the data outside learning or portfolio use.
