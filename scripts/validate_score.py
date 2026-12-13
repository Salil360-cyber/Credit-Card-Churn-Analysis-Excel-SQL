"""
Checks the risk score in Python: AUC (how well the score ranks churners above non-churners) on all, train and test customers.
AUC = chance that a randomly chosen churner has a higher score than a randomly chosen non-churner (0.5 = no skill, 1.0 = perfect).
Writes results/risk_score_validation.txt.   Run: python scripts/validate_score.py
"""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
d = pd.read_csv(ROOT / "data" / "cleaned_data.csv")
d["churn"] = (d.Attrition_Flag == "Churned").astype(int)


def auc(sub):
    r = sub["Risk_Score"].rank(method="average")          # ties get the average rank
    n1 = sub.churn.sum()
    n0 = len(sub) - n1
    return (r[sub.churn == 1].sum() - n1 * (n1 + 1) / 2) / (n1 * n0)


lines = []
for name, sub in [("All", d), ("Train", d[d.Dataset_Split == "Train"]), ("Test", d[d.Dataset_Split == "Test"])]:
    lines.append(f"AUC {name:<5} (n={len(sub):>6,}): {auc(sub):.3f}")
# simple comparison: score from one signal only
one = d.copy()
one["Risk_Score"] = -one["Total_Trans_Ct"]
lines.append(f"AUC Test, using only 'fewer transactions = riskier': {auc(one[one.Dataset_Split == 'Test']):.3f}")
text = "\n".join(lines)
(ROOT / "results" / "risk_score_validation.txt").write_text(text + "\n")
print(text)
