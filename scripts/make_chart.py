"""Draws docs/churn_overview.png from data/cleaned_data.csv.   Run: python scripts/make_chart.py"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
d = pd.read_csv(ROOT / "data" / "cleaned_data.csv")
d["churn"] = (d.Attrition_Flag == "Churned").astype(int)
BLUE, RED, GREY, NAVY = "#2F6DB5", "#C0392B", "#8A97A6", "#1B2F4B"
plt.rcParams.update({"font.family": "DejaVu Sans", "axes.spines.top": False, "axes.spines.right": False, "font.size": 10})

fig, ax = plt.subplots(2, 2, figsize=(13, 8.6))
fig.suptitle("Credit card customer churn: 10,127 customers, 16.1% churned", fontsize=15, fontweight="bold", color=NAVY, x=0.06, ha="left")
overall = d.churn.mean() * 100

# 1 card category
g = d.groupby("Card_Category").churn.agg(["count", "mean"]).reindex(["Blue", "Silver", "Gold", "Platinum"])
a = ax[0, 0]
bars = a.bar(g.index, g["mean"] * 100, color=BLUE, width=0.6)
for b, (n, m) in zip(bars, g.itertuples(index=False)):
    a.text(b.get_x() + b.get_width() / 2, max(m * 100, overall) + 0.9, f"{m*100:.1f}%\n(n={n:,})", ha="center", va="bottom", fontsize=9)
a.axhline(overall, color=GREY, ls="--", lw=1, label="overall 16.1%"); a.legend(frameon=False, loc="upper left")
a.set_ylim(0, 32); a.set_title("Churn rate by card category", loc="left", fontweight="bold", color=NAVY); a.set_ylabel("% churned")

# 2 transactions band
bands = [(10, 30, "10-30"), (31, 40, "31-40"), (41, 50, "41-50"), (51, 60, "51-60"), (61, 70, "61-70"), (71, 80, "71-80"), (81, 100, "81-100"), (101, 200, "101+")]
rates = [d[(d.Total_Trans_Ct >= lo) & (d.Total_Trans_Ct <= hi)].churn.mean() * 100 for lo, hi, _ in bands]
a = ax[0, 1]
bars = a.bar([b[2] for b in bands], rates, color=RED, width=0.65)
for b, v in zip(bars, rates):
    a.text(b.get_x() + b.get_width() / 2, v + 0.8, f"{v:.0f}%", ha="center", fontsize=9)
a.set_ylim(0, 58); a.set_title("Churn rate by transactions in 12 months", loc="left", fontweight="bold", color=NAVY)
a.set_xlabel("Number of transactions"); a.set_ylabel("% churned")

# 3 risk tier all vs test
a = ax[1, 0]
tiers = ["High", "Medium", "Low"]
x = np.arange(3); w = 0.36
allr = [d[d.Risk_Tier == t].churn.mean() * 100 for t in tiers]
tst = d[d.Dataset_Split == "Test"]
tr = [tst[tst.Risk_Tier == t].churn.mean() * 100 for t in tiers]
b1 = a.bar(x - w / 2, allr, w, color=NAVY, label="All customers")
b2 = a.bar(x + w / 2, tr, w, color=BLUE, label="Test group (30%)")
for bars_ in (b1, b2):
    for b in bars_:
        a.text(b.get_x() + b.get_width() / 2, b.get_height() + 1, f"{b.get_height():.1f}%", ha="center", fontsize=9)
a.set_xticks(x); a.set_xticklabels([f"{t} risk" for t in tiers]); a.set_ylim(0, 72)
a.axhline(overall, color=GREY, ls="--", lw=1)
a.set_title("Churn rate by risk tier", loc="left", fontweight="bold", color=NAVY); a.legend(frameon=False, loc="upper right"); a.set_ylabel("% churned")

# 4 gains by risk decile
s = d.sort_values(["Risk_Score", "Total_Trans_Ct", "CLIENTNUM"], ascending=[False, True, True]).reset_index(drop=True)
s["decile"] = np.floor(np.arange(len(s)) * 10 / len(s)).astype(int) + 1
cum = s.groupby("decile").churn.sum().cumsum() / s.churn.sum() * 100
a = ax[1, 1]
a.plot([0] + list(cum.index), [0] + list(cum.values), color=RED, marker="o", lw=2, label="Risk score")
a.plot([0, 10], [0, 100], color=GREY, ls="--", lw=1, label="No skill (random order)")
a.text(1.3, 28, f"top 10% of customers\n= {cum.iloc[0]:.1f}% of churners", fontsize=9, color=RED)
a.set_xlabel("Customers sorted from highest to lowest risk score (deciles)"); a.set_ylabel("% of all churners caught")
a.set_xticks(range(0, 11)); a.set_ylim(0, 105)
a.set_title("How quickly the score finds churners", loc="left", fontweight="bold", color=NAVY); a.legend(frameon=False, loc="lower right")

fig.text(0.06, 0.005, "Source: public Kaggle 'Credit Card customers' dataset (BankChurners). Risk score: 6 rules, see Risk_Rules sheet / sql/06.", fontsize=8, color=GREY)
plt.tight_layout(rect=(0, 0.02, 1, 0.95))
(ROOT / "docs").mkdir(exist_ok=True)
fig.savefig(ROOT / "docs" / "churn_overview.png", dpi=130)
print("saved docs/churn_overview.png")
