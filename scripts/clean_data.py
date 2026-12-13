"""
Cleans BankChurners_raw.csv and adds the derived columns used by the Excel workbook, the SQL project and Power BI.

Input : data/BankChurners_raw.csv   (public Kaggle dataset, 10,127 customers, 23 columns)
Output: data/cleaned_data.csv, data/cleaning_log.json, results/retention_target_list.csv

Run:  python scripts/clean_data.py
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
raw = pd.read_csv(ROOT / "data" / "BankChurners_raw.csv")
log = {"raw_rows": int(len(raw)), "raw_columns": int(raw.shape[1])}

# ---------------------------------------------------------------- quality checks on the raw file
nb_cols = [c for c in raw.columns if c.startswith("Naive_Bayes")]
log["naive_bayes_columns_dropped"] = len(nb_cols)
df = raw.drop(columns=nb_cols).copy()

log["duplicate_rows"] = int(df.duplicated().sum())
log["duplicate_clientnum"] = int(df["CLIENTNUM"].duplicated().sum())
log["blank_cells"] = int(df.isna().sum().sum())
log["open_to_buy_mismatch"] = int(((df.Credit_Limit - df.Total_Revolving_Bal - df.Avg_Open_To_Buy).abs() > 0.5).sum())
log["utilization_mismatch"] = int(((df.Total_Revolving_Bal / df.Credit_Limit - df.Avg_Utilization_Ratio).abs() > 0.001).sum())
log["unknown_education"] = int((df.Education_Level == "Unknown").sum())
log["unknown_marital"] = int((df.Marital_Status == "Unknown").sum())
log["unknown_income"] = int((df.Income_Category == "Unknown").sum())
log["age_min_max"] = [int(df.Customer_Age.min()), int(df.Customer_Age.max())]
log["trans_ct_min_max"] = [int(df.Total_Trans_Ct.min()), int(df.Total_Trans_Ct.max())]
log["credit_limit_min_max"] = [float(df.Credit_Limit.min()), float(df.Credit_Limit.max())]
log["customers_with_zero_revolving_balance"] = int((df.Total_Revolving_Bal == 0).sum())
log["customers_with_zero_utilization"] = int((df.Avg_Utilization_Ratio == 0).sum())

# ---------------------------------------------------------------- cleaning
df["Attrition_Flag"] = df["Attrition_Flag"].map({"Attrited Customer": "Churned", "Existing Customer": "Active"})
assert df["Attrition_Flag"].notna().all()
df = df.rename(columns={"Months_on_book": "Months_on_Book"})

# ---------------------------------------------------------------- derived columns (same rules as Excel and SQL)
def age_group(a):
    return "Under 35" if a < 35 else "35-44" if a < 45 else "45-54" if a < 55 else "55-64" if a < 65 else "65+"

def spend_tier(x):
    return "Low" if x < 2500 else "Medium" if x < 5000 else "High" if x < 10000 else "Premium"

df["Age_Group"] = df.Customer_Age.map(age_group)
df["Spend_Tier"] = df.Total_Trans_Amt.map(spend_tier)

# Risk score, 0-100. Points and thresholds are listed on the Risk_Rules sheet of the workbook and in sql/06.
s = np.zeros(len(df), dtype=int)
s += np.select([df.Total_Trans_Ct <= 55, df.Total_Trans_Ct <= 65], [30, 10], 0)
s += np.select([df.Total_Ct_Chng_Q4_Q1 < 0.5, df.Total_Ct_Chng_Q4_Q1 < 0.7], [25, 10], 0)
s += np.where(df.Total_Revolving_Bal == 0, 15, 0)
s += np.select([df.Total_Relationship_Count <= 2, df.Total_Relationship_Count == 3], [10, 4], 0)
s += np.select([df.Contacts_Count_12_mon >= 5, df.Contacts_Count_12_mon == 4], [15, 8], 0)
s += np.where(df.Months_Inactive_12_mon >= 3, 5, 0)
df["Risk_Score"] = s
df["Risk_Tier"] = np.select([s >= 50, s >= 30], ["High", "Medium"], "Low")

# 70/30 split, fixed seed, used only to check the score on customers that were not used to pick its thresholds
rng = np.random.RandomState(7)
df["Dataset_Split"] = np.where(rng.rand(len(df)) < 0.7, "Train", "Test")

df.to_csv(ROOT / "data" / "cleaned_data.csv", index=False)

# ---------------------------------------------------------------- numbers the other tools must reproduce
ch = (df.Attrition_Flag == "Churned")
log["clean_rows"] = int(len(df))
log["clean_columns"] = int(df.shape[1])
log["churned"] = int(ch.sum())
log["churn_rate_pct"] = round(ch.mean() * 100, 2)
log["split_counts"] = df.Dataset_Split.value_counts().to_dict()
tiers = {}
for split in ["All", "Train", "Test"]:
    sub = df if split == "All" else df[df.Dataset_Split == split]
    sc = (sub.Attrition_Flag == "Churned")
    tiers[split] = {}
    for t in ["High", "Medium", "Low"]:
        m = sub.Risk_Tier == t
        tiers[split][t] = {"customers": int(m.sum()), "churned": int(sc[m].sum()),
                           "churn_rate_pct": round(sc[m].mean() * 100, 1),
                           "share_of_churners_pct": round(sc[m].sum() / sc.sum() * 100, 1)}
log["risk_tiers"] = tiers
log["spend_tier_counts"] = df.Spend_Tier.value_counts().to_dict()

# active customers in the High tier = the retention target list
tgt = df[(df.Attrition_Flag == "Active") & (df.Risk_Tier == "High")].sort_values(["Total_Trans_Amt", "CLIENTNUM"], ascending=[False, True])
log["retention_targets"] = int(len(tgt))
log["retention_targets_annual_spend"] = int(tgt.Total_Trans_Amt.sum())
log["active_customers"] = int((~ch).sum())
log["active_annual_spend"] = int(df[~ch].Total_Trans_Amt.sum())
keep = ["CLIENTNUM", "Customer_Age", "Card_Category", "Income_Category", "Total_Trans_Amt", "Total_Trans_Ct",
        "Total_Ct_Chng_Q4_Q1", "Months_Inactive_12_mon", "Contacts_Count_12_mon", "Total_Relationship_Count",
        "Total_Revolving_Bal", "Risk_Score"]
(ROOT / "results").mkdir(exist_ok=True)
tgt[keep].to_csv(ROOT / "results" / "retention_target_list.csv", index=False)

(ROOT / "data" / "cleaning_log.json").write_text(json.dumps(log, indent=2, default=int))
print(json.dumps(log, indent=2, default=int))
