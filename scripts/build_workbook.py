"""
Builds Credit_Card_Churn_Analysis.xlsx.

Raw_Data     : data/BankChurners_raw.csv exactly as received (never edited).
Customer_Data: cleaned values from data/cleaned_data.csv plus live formula columns (Age_Group, Spend_Tier, Risk_Score, Risk_Tier, Churn_Flag).
Every summary table, the risk validation and the dashboard cards are formulas. Rule thresholds live on Risk_Rules.

Run:  python scripts/clean_data.py && python scripts/build_workbook.py
"""
import json
from pathlib import Path

import pandas as pd
from openpyxl import Workbook
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.chart.label import DataLabelList
from openpyxl.formatting.rule import ColorScaleRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter as L
from openpyxl.workbook.defined_name import DefinedName
from openpyxl.worksheet.datavalidation import DataValidation

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "Credit_Card_Churn_Analysis.xlsx"
log = json.loads((ROOT / "data" / "cleaning_log.json").read_text())
raw = pd.read_csv(ROOT / "data" / "BankChurners_raw.csv")
cl = pd.read_csv(ROOT / "data" / "cleaned_data.csv")
tgt = pd.read_csv(ROOT / "results" / "retention_target_list.csv")
N = len(cl)
LAST = N + 1
RAW_LAST = len(raw) + 1

NAVY, BLUE, LIGHT, GREY, RED, TEAL = "1B2F4B", "2F6DB5", "E9EFF7", "5B6B7A", "C0392B", "0B7A75"
FONT = "Arial"
f = lambda **k: Font(name=FONT, **k)
thin = Side(style="thin", color="C9D3DE")
box = Border(left=thin, right=thin, top=thin, bottom=thin)

wb = Workbook()
wb.remove(wb.active)

# column letters on Customer_Data
COL = {c: L(i + 1) for i, c in enumerate(cl.columns)}
# cl columns: ... Dataset_Split, Age_Group, Spend_Tier, Risk_Score, Risk_Tier  (derived ones become formulas)
base_cols = [c for c in cl.columns if c not in ("Age_Group", "Spend_Tier", "Risk_Score", "Risk_Tier")]
derived = ["Age_Group", "Spend_Tier", "Risk_Score", "Risk_Tier", "Churn_Flag"]
cols = base_cols + derived
COL = {c: L(i + 1) for i, c in enumerate(cols)}


def rng(name):
    return f"Customer_Data!${COL[name]}$2:${COL[name]}${LAST}"


def header(ws, row, labels, start_col=1, fill=NAVY):
    for i, t in enumerate(labels):
        c = ws.cell(row=row, column=start_col + i, value=t)
        c.font = f(bold=True, color="FFFFFF", size=10)
        c.fill = PatternFill("solid", fgColor=fill)
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        c.border = box


def title(ws, text, sub=None):
    ws.sheet_view.showGridLines = False
    ws["A1"] = text
    ws["A1"].font = f(bold=True, size=14, color=NAVY)
    if sub:
        ws["A2"] = sub
        ws["A2"].font = f(italic=True, color=GREY, size=9)


def body(c, fmt=None, bold=False, fill=None):
    c.font = f(bold=bold)
    c.border = box
    if fmt:
        c.number_format = fmt
    if fill:
        c.fill = PatternFill("solid", fgColor=fill)


# ============================ Risk_Rules (inputs) ============================
rr = wb.create_sheet("Risk_Rules")
title(rr, "Risk score rules and cut-offs",
      "Blue cells are inputs: change a threshold or point value and every Risk_Score, Risk_Tier and summary updates.")
header(rr, 4, ["Signal", "Column used", "Strong: threshold", "Strong: points", "Mild: threshold", "Mild: points", "Why it was chosen"])
rules = [
    ("Few transactions in 12 months", "Total_Trans_Ct", ("R_Ct_T1", 55, "<="), ("R_Ct_P1", 30), ("R_Ct_T2", 65, "<="), ("R_Ct_P2", 10),
     "Churn is 37% at 55 or fewer transactions, 12% at 56-65 and 3% above 65."),
    ("Transactions fell from Q1 to Q4", "Total_Ct_Chng_Q4_Q1", ("R_Chg_T1", 0.5, "<"), ("R_Chg_P1", 25), ("R_Chg_T2", 0.7, "<"), ("R_Chg_P2", 10),
     "Below 0.5 (activity more than halved) churn is 40-60%; at 0.7 and above it is 7-8%."),
    ("No revolving balance", "Total_Revolving_Bal", ("R_Zero_T", 0, "="), ("R_Zero_P", 15), None, None,
     "Zero-balance customers churn at 36% versus 10% for the rest."),
    ("Few products with the bank", "Total_Relationship_Count", ("R_Rel_T1", 2, "<="), ("R_Rel_P1", 10), ("R_Rel_T2", 3, "="), ("R_Rel_P2", 4),
     "Customers holding 1-2 products churn at 26-28%; with 4+ products 10-12%."),
    ("Many contacts with the bank", "Contacts_Count_12_mon", ("R_Con_T1", 5, ">="), ("R_Con_P1", 15), ("R_Con_T2", 4, "="), ("R_Con_P2", 8),
     "5+ contacts: churn above 33% (all 54 customers with 6 contacts churned). 4 contacts: 23%."),
    ("Several inactive months", "Months_Inactive_12_mon", ("R_Inact_T", 3, ">="), ("R_Inact_P", 5), None, None,
     "Small effect on its own (3 months: 21%, 4 months: 30%), so only 5 points."),
]
r = 5
for sig, colname, strong, spts, mild, mpts, why in rules:
    rr.cell(row=r, column=1, value=sig)
    rr.cell(row=r, column=2, value=colname)
    # strong
    nm, val, op = strong
    c = rr.cell(row=r, column=3, value=val); c.font = f(color="0000FF", bold=True); c.fill = PatternFill("solid", fgColor="FFF9DB"); c.number_format = "General"
    rr.cell(row=r, column=3).alignment = Alignment(horizontal="center")
    wb.defined_names[nm] = DefinedName(nm, attr_text=f"Risk_Rules!$C${r}")
    nm, val = spts
    c = rr.cell(row=r, column=4, value=val); c.font = f(color="0000FF", bold=True); c.fill = PatternFill("solid", fgColor="FFF9DB")
    wb.defined_names[nm] = DefinedName(nm, attr_text=f"Risk_Rules!$D${r}")
    if mild:
        nm, val, op = mild
        c = rr.cell(row=r, column=5, value=val); c.font = f(color="0000FF", bold=True); c.fill = PatternFill("solid", fgColor="FFF9DB")
        wb.defined_names[nm] = DefinedName(nm, attr_text=f"Risk_Rules!$E${r}")
        nm, val = mpts
        c = rr.cell(row=r, column=6, value=val); c.font = f(color="0000FF", bold=True); c.fill = PatternFill("solid", fgColor="FFF9DB")
        wb.defined_names[nm] = DefinedName(nm, attr_text=f"Risk_Rules!$F${r}")
    else:
        rr.cell(row=r, column=5, value="-"); rr.cell(row=r, column=6, value="-")
    rr.cell(row=r, column=7, value=why)
    for cc in range(1, 8):
        cell = rr.cell(row=r, column=cc)
        cell.border = box
        if cc in (1, 2, 7):
            cell.font = f()
        cell.alignment = Alignment(wrap_text=True, vertical="center", horizontal="left" if cc in (1, 2, 7) else "center")
    rr.row_dimensions[r].height = 42
    r += 1
rr["A12"] = "How the condition is read"
rr["A12"].font = f(bold=True, color=TEAL)
rr["A13"] = ("Transactions: Total_Trans_Ct <= threshold. Change: Total_Ct_Chng_Q4_Q1 < threshold. Balance: Total_Revolving_Bal = 0. "
             "Products: <= strong threshold, or = mild threshold. Contacts: >= strong threshold, or = mild threshold. Inactive: >= threshold. "
             "Strong points are used first; the mild points apply only if the strong condition is not met.")
rr["A13"].font = f(color=GREY); rr["A13"].alignment = Alignment(wrap_text=True, vertical="top")
rr.merge_cells("A13:G13"); rr.row_dimensions[13].height = 48

rr["A15"] = "Tier cut-offs (score 0-100)"; rr["A15"].font = f(bold=True, color=TEAL)
for i, (nm, label, val) in enumerate([("Tier_High", "High tier: score at or above", 50), ("Tier_Med", "Medium tier: score at or above", 30)]):
    rr.cell(row=16 + i, column=1, value=label).font = f()
    c = rr.cell(row=16 + i, column=3, value=val); c.font = f(color="0000FF", bold=True); c.fill = PatternFill("solid", fgColor="FFF9DB"); c.border = box
    wb.defined_names[nm] = DefinedName(nm, attr_text=f"Risk_Rules!$C${16 + i}")
rr["A19"] = "Spend tier cut-offs (Total_Trans_Amt, 12 months)"; rr["A19"].font = f(bold=True, color=TEAL)
for i, (nm, label, val) in enumerate([("Spend_Med", "Medium: at or above", 2500), ("Spend_High", "High: at or above", 5000), ("Spend_Prem", "Premium: at or above", 10000)]):
    rr.cell(row=20 + i, column=1, value=label).font = f()
    c = rr.cell(row=20 + i, column=3, value=val); c.font = f(color="0000FF", bold=True); c.fill = PatternFill("solid", fgColor="FFF9DB"); c.border = box
    c.number_format = "#,##0"
    wb.defined_names[nm] = DefinedName(nm, attr_text=f"Risk_Rules!$C${20 + i}")
rr["A24"] = ("Thresholds were chosen by looking at churn rates in bands of each column (see Behaviour_Drivers). "
             "Risk_Summary shows how the score behaves on a 30% test group that was kept aside.")
rr["A24"].font = f(italic=True, color=GREY, size=9)
for col, w in zip("ABCDEFG", [34, 26, 17, 14, 15, 12, 78]):
    rr.column_dimensions[col].width = w
rr.row_dimensions[4].height = 30

# ============================ Customer_Data ============================
cd = wb.create_sheet("Customer_Data")
header(cd, 1, cols)
for j in range(len(base_cols), len(cols)):
    cd.cell(row=1, column=j + 1).fill = PatternFill("solid", fgColor=TEAL)
c_ = COL
score_f = (
    "=IF({ct}<=R_Ct_T1,R_Ct_P1,IF({ct}<=R_Ct_T2,R_Ct_P2,0))"
    "+IF({chg}<R_Chg_T1,R_Chg_P1,IF({chg}<R_Chg_T2,R_Chg_P2,0))"
    "+IF({bal}=R_Zero_T,R_Zero_P,0)"
    "+IF({rel}<=R_Rel_T1,R_Rel_P1,IF({rel}=R_Rel_T2,R_Rel_P2,0))"
    "+IF({con}>=R_Con_T1,R_Con_P1,IF({con}=R_Con_T2,R_Con_P2,0))"
    "+IF({ina}>=R_Inact_T,R_Inact_P,0)"
)
base_idx = {c: i + 1 for i, c in enumerate(base_cols)}
for i, row in enumerate(cl[base_cols].itertuples(index=False), start=2):
    for j, v in enumerate(row, start=1):
        if hasattr(v, "item"):
            v = v.item()
        cd.cell(row=i, column=j, value=v)
    cd.cell(row=i, column=base_idx["Credit_Limit"]).number_format = "#,##0.0"
    ci = lambda name: f"{c_[name]}{i}"
    cd[f"{c_['Age_Group']}{i}"] = (f'=IF({ci("Customer_Age")}<35,"Under 35",IF({ci("Customer_Age")}<45,"35-44",'
                                   f'IF({ci("Customer_Age")}<55,"45-54",IF({ci("Customer_Age")}<65,"55-64","65+"))))')
    cd[f"{c_['Spend_Tier']}{i}"] = (f'=IF({ci("Total_Trans_Amt")}<Spend_Med,"Low",IF({ci("Total_Trans_Amt")}<Spend_High,"Medium",'
                                    f'IF({ci("Total_Trans_Amt")}<Spend_Prem,"High","Premium")))')
    cd[f"{c_['Risk_Score']}{i}"] = score_f.format(ct=ci("Total_Trans_Ct"), chg=ci("Total_Ct_Chng_Q4_Q1"), bal=ci("Total_Revolving_Bal"),
                                                  rel=ci("Total_Relationship_Count"), con=ci("Contacts_Count_12_mon"), ina=ci("Months_Inactive_12_mon"))
    cd[f"{c_['Risk_Tier']}{i}"] = f'=IF({ci("Risk_Score")}>=Tier_High,"High",IF({ci("Risk_Score")}>=Tier_Med,"Medium","Low"))'
    cd[f"{c_['Churn_Flag']}{i}"] = f'=IF({ci("Attrition_Flag")}="Churned",1,0)'
for i, name in enumerate(cols, start=1):
    cd.column_dimensions[L(i)].width = max(11, min(22, len(name) + 2))
cd.row_dimensions[1].height = 44
cd.freeze_panes = "B2"
cd.auto_filter.ref = f"A1:{L(len(cols))}{LAST}"

# ============================ Raw_Data ============================
rw = wb.create_sheet("Raw_Data")
rw.append(list(raw.columns))
for row in raw.itertuples(index=False):
    rw.append([v.item() if hasattr(v, "item") else v for v in row])
for i in range(1, len(raw.columns) + 1):
    rw.cell(row=1, column=i).font = f(bold=True)
    rw.column_dimensions[L(i)].width = 14
rw.freeze_panes = "B2"

# ============================ Segments ============================
sg = wb.create_sheet("Segments")
title(sg, "Churn by customer segment",
      "Churn rate = churned customers / customers in the segment. Spend and credit limit are averages per customer. 'Unknown' is a value in the source data.")
seg_defs = [
    ("Card category", "Card_Category", ["Blue", "Silver", "Gold", "Platinum"]),
    ("Income category", "Income_Category", ["Less than $40K", "$40K - $60K", "$60K - $80K", "$80K - $120K", "$120K +", "Unknown"]),
    ("Age group", "Age_Group", ["Under 35", "35-44", "45-54", "55-64", "65+"]),
    ("Spend tier (12-month spend)", "Spend_Tier", ["Low", "Medium", "High", "Premium"]),
    ("Gender", "Gender", ["F", "M"]),
    ("Education level", "Education_Level", ["Uneducated", "High School", "College", "Graduate", "Post-Graduate", "Doctorate", "Unknown"]),
]
SEG = {}  # name -> (first_row, last_row)
r = 4
for label, colname, values in seg_defs:
    sg.cell(row=r, column=1, value=label).font = f(bold=True, color=TEAL, size=11)
    header(sg, r + 1, [label.split(" (")[0], "Customers", "% of customers", "Churned", "Churn rate", "Avg annual spend", "Avg credit limit"])
    first = r + 2
    for k, v in enumerate(values):
        rr_ = first + k
        sg.cell(row=rr_, column=1, value=v)
        sg.cell(row=rr_, column=2, value=f'=COUNTIFS({rng(colname)},$A{rr_})')
        sg.cell(row=rr_, column=4, value=f'=COUNTIFS({rng(colname)},$A{rr_},{rng("Attrition_Flag")},"Churned")')
        sg.cell(row=rr_, column=5, value=f"=IFERROR(D{rr_}/B{rr_},0)")
        sg.cell(row=rr_, column=6, value=f'=IFERROR(AVERAGEIFS({rng("Total_Trans_Amt")},{rng(colname)},$A{rr_}),0)')
        sg.cell(row=rr_, column=7, value=f'=IFERROR(AVERAGEIFS({rng("Credit_Limit")},{rng(colname)},$A{rr_}),0)')
    lastv = first + len(values) - 1
    tot = lastv + 1
    for k in range(len(values)):
        sg.cell(row=first + k, column=3, value=f"=B{first + k}/$B${tot}")
    sg.cell(row=tot, column=1, value="Total")
    sg.cell(row=tot, column=2, value=f"=SUM(B{first}:B{lastv})")
    sg.cell(row=tot, column=3, value=f"=SUM(C{first}:C{lastv})")
    sg.cell(row=tot, column=4, value=f"=SUM(D{first}:D{lastv})")
    sg.cell(row=tot, column=5, value=f"=IFERROR(D{tot}/B{tot},0)")
    sg.cell(row=tot, column=6, value=f'=AVERAGE({rng("Total_Trans_Amt")})')
    sg.cell(row=tot, column=7, value=f'=AVERAGE({rng("Credit_Limit")})')
    for rr_ in range(first, tot + 1):
        for cc in range(1, 8):
            body(sg.cell(row=rr_, column=cc), bold=(rr_ == tot), fill=(LIGHT if rr_ == tot else None))
        sg.cell(row=rr_, column=2).number_format = "#,##0"
        sg.cell(row=rr_, column=4).number_format = "#,##0"
        sg.cell(row=rr_, column=3).number_format = "0.0%"
        sg.cell(row=rr_, column=5).number_format = "0.0%"
        sg.cell(row=rr_, column=6).number_format = "#,##0"
        sg.cell(row=rr_, column=7).number_format = "#,##0"
    SEG[colname] = (first, lastv, tot)
    r = tot + 3
for col, w in zip("ABCDEFG", [24, 12, 14, 11, 12, 17, 16]):
    sg.column_dimensions[col].width = w
sg.cell(row=r - 1, column=1, value="Small groups (Platinum 20, Gold 116, Doctorate 451 customers) give unstable rates: one customer moves the rate a lot.").font = f(italic=True, color=GREY, size=9)

# ============================ Behaviour_Drivers ============================
bd = wb.create_sheet("Behaviour_Drivers")
title(bd, "What behaviour goes with churn",
      "Each table groups customers by one behaviour column. From (>=) and To (<) are editable; churn rate = churned / customers.")
BEH = {}
r = 4


def band_table(ws, r, label, colname, bands, int_to_inclusive=False):
    ws.cell(row=r, column=1, value=label).font = f(bold=True, color=TEAL, size=11)
    header(ws, r + 1, ["Band", "From (>=)", "To (<)", "Customers", "Churned", "Churn rate"])
    first = r + 2
    for k, (name, lo, hi) in enumerate(bands):
        rr_ = first + k
        ws.cell(row=rr_, column=1, value=name)
        c1 = ws.cell(row=rr_, column=2, value=lo); c1.font = f(color="0000FF")
        c2 = ws.cell(row=rr_, column=3, value=hi); c2.font = f(color="0000FF")
        ws.cell(row=rr_, column=4, value=f'=COUNTIFS({rng(colname)},">="&$B{rr_},{rng(colname)},"<"&$C{rr_})')
        ws.cell(row=rr_, column=5, value=f'=COUNTIFS({rng(colname)},">="&$B{rr_},{rng(colname)},"<"&$C{rr_},{rng("Attrition_Flag")},"Churned")')
        ws.cell(row=rr_, column=6, value=f"=IFERROR(E{rr_}/D{rr_},0)")
    lastv = first + len(bands) - 1
    tot = lastv + 1
    ws.cell(row=tot, column=1, value="Total")
    ws.cell(row=tot, column=4, value=f"=SUM(D{first}:D{lastv})")
    ws.cell(row=tot, column=5, value=f"=SUM(E{first}:E{lastv})")
    ws.cell(row=tot, column=6, value=f"=IFERROR(E{tot}/D{tot},0)")
    for rr_ in range(first, tot + 1):
        for cc in range(1, 7):
            body(ws.cell(row=rr_, column=cc), bold=(rr_ == tot), fill=(LIGHT if rr_ == tot else None))
        ws.cell(row=rr_, column=4).number_format = "#,##0"
        ws.cell(row=rr_, column=5).number_format = "#,##0"
        ws.cell(row=rr_, column=6).number_format = "0.0%"
        if rr_ < tot:
            ws.cell(row=rr_, column=2).font = f(color="0000FF"); ws.cell(row=rr_, column=3).font = f(color="0000FF")
    return first, lastv, tot


ct_bands = [("10-30", 0, 31), ("31-40", 31, 41), ("41-50", 41, 51), ("51-60", 51, 61), ("61-70", 61, 71),
            ("71-80", 71, 81), ("81-100", 81, 101), ("101+", 101, 1000)]
BEH["ct"] = band_table(bd, r, "Transactions in the last 12 months (Total_Trans_Ct)", "Total_Trans_Ct", ct_bands)
r = BEH["ct"][2] + 3
chg_bands = [("Below 0.4", 0, 0.4), ("0.4 - 0.5", 0.4, 0.5), ("0.5 - 0.6", 0.5, 0.6), ("0.6 - 0.7", 0.6, 0.7),
             ("0.7 - 0.8", 0.7, 0.8), ("0.8 - 1.0", 0.8, 1.0), ("1.0 and above", 1.0, 100)]
BEH["chg"] = band_table(bd, r, "Change in transaction count, Q4 vs Q1 (Total_Ct_Chng_Q4_Q1; 1.0 = no change)", "Total_Ct_Chng_Q4_Q1", chg_bands)
r = BEH["chg"][2] + 3
con_bands = [(str(k), k, k + 1) for k in range(0, 7)]
BEH["con"] = band_table(bd, r, "Contacts with the bank in 12 months (Contacts_Count_12_mon)", "Contacts_Count_12_mon", con_bands)
r = BEH["con"][2] + 3
ina_bands = [(str(k), k, k + 1) for k in range(0, 7)]
BEH["ina"] = band_table(bd, r, "Inactive months in 12 months (Months_Inactive_12_mon)", "Months_Inactive_12_mon", ina_bands)
r = BEH["ina"][2] + 3
rel_bands = [(str(k), k, k + 1) for k in range(1, 7)]
BEH["rel"] = band_table(bd, r, "Products held with the bank (Total_Relationship_Count)", "Total_Relationship_Count", rel_bands)
r = BEH["rel"][2] + 3
bal_bands = [("Zero balance", 0, 1), ("Has balance", 1, 100000)]
BEH["bal"] = band_table(bd, r, "Revolving balance (Total_Revolving_Bal)", "Total_Revolving_Bal", bal_bands)
r = BEH["bal"][2] + 2
bd.cell(row=r, column=1, value=("Caution: the data is one snapshot with no dates. Falling activity may be a result of a customer leaving, "
                                "not only an early warning, so these patterns show who looks like a churner, not proof of cause.")).font = f(italic=True, color=GREY, size=9)
for col, w in zip("ABCDEF", [30, 11, 11, 12, 11, 12]):
    bd.column_dimensions[col].width = w
bd.column_dimensions["A"].width = 38
for key in ("ct", "chg", "con", "ina", "rel", "bal"):
    first, lastv, tot = BEH[key]
    bd.conditional_formatting.add(f"F{first}:F{lastv}", ColorScaleRule(start_type="num", start_value=0, start_color="FFFFFF", end_type="num", end_value=0.6, end_color="F4A59A"))

# ============================ Risk_Summary ============================
rs = wb.create_sheet("Risk_Summary")
title(rs, "How well does the risk score separate churners?",
      "Test = 30% of customers kept aside (Dataset_Split = Test). Lift = churn rate in the tier / overall churn rate. High tier is read as 'predicted to churn'.")
tiers = ["High", "Medium", "Low"]
RS = {}
r = 4
for split in ["All customers", "Train (70%)", "Test (30%)"]:
    sp = None if split.startswith("All") else ("Train" if split.startswith("Train") else "Test")
    rs.cell(row=r, column=1, value=split).font = f(bold=True, color=TEAL, size=11)
    header(rs, r + 1, ["Risk tier", "Customers", "% of customers", "Churned", "Churn rate", "% of all churners", "Lift"])
    first = r + 2
    extra = f',{rng("Dataset_Split")},"{sp}"' if sp else ""
    for k, t in enumerate(tiers):
        rr_ = first + k
        rs.cell(row=rr_, column=1, value=t)
        rs.cell(row=rr_, column=2, value=f'=COUNTIFS({rng("Risk_Tier")},$A{rr_}{extra})')
        rs.cell(row=rr_, column=4, value=f'=COUNTIFS({rng("Risk_Tier")},$A{rr_},{rng("Attrition_Flag")},"Churned"{extra})')
        rs.cell(row=rr_, column=5, value=f"=IFERROR(D{rr_}/B{rr_},0)")
    tot = first + 3
    for k in range(3):
        rr_ = first + k
        rs.cell(row=rr_, column=3, value=f"=B{rr_}/$B${tot}")
        rs.cell(row=rr_, column=6, value=f"=D{rr_}/$D${tot}")
        rs.cell(row=rr_, column=7, value=f"=E{rr_}/$E${tot}")
    rs.cell(row=tot, column=1, value="Total")
    rs.cell(row=tot, column=2, value=f"=SUM(B{first}:B{first + 2})")
    rs.cell(row=tot, column=3, value=f"=SUM(C{first}:C{first + 2})")
    rs.cell(row=tot, column=4, value=f"=SUM(D{first}:D{first + 2})")
    rs.cell(row=tot, column=5, value=f"=IFERROR(D{tot}/B{tot},0)")
    rs.cell(row=tot, column=6, value=f"=SUM(F{first}:F{first + 2})")
    rs.cell(row=tot, column=7, value="")
    for rr_ in range(first, tot + 1):
        for cc in range(1, 8):
            body(rs.cell(row=rr_, column=cc), bold=(rr_ == tot), fill=(LIGHT if rr_ == tot else None))
        rs.cell(row=rr_, column=2).number_format = "#,##0"; rs.cell(row=rr_, column=4).number_format = "#,##0"
        for cc in (3, 5, 6):
            rs.cell(row=rr_, column=cc).number_format = "0.0%"
        rs.cell(row=rr_, column=7).number_format = '0.0"x"'
    RS[split] = (first, tot)
    r = tot + 3

# High tier read as "predicted churn"
tf, tt = RS["Test (30%)"]
rs.cell(row=r, column=1, value="High tier as a churn alert (test group)").font = f(bold=True, color=TEAL, size=11)
header(rs, r + 1, ["Measure", "Value", "Meaning"])
meas = [
    ("Precision", f"=E{tf}", "Of customers flagged High, the share that really churned."),
    ("Recall", f"=F{tf}", "Of all churners, the share that were flagged High."),
    ("Overall churn rate (test)", f"=E{tt}", "Churn rate if nobody is flagged."),
    ("Lift of High tier", f"=G{tf}", "How many times more likely a High customer is to churn than an average one."),
]
for k, (a, b, c) in enumerate(meas):
    rr_ = r + 2 + k
    rs.cell(row=rr_, column=1, value=a); rs.cell(row=rr_, column=2, value=b); rs.cell(row=rr_, column=3, value=c)
    for cc in (1, 2, 3):
        body(rs.cell(row=rr_, column=cc))
    rs.cell(row=rr_, column=2).number_format = '0.0"x"' if "Lift" in a else "0.0%"
    rs.merge_cells(start_row=rr_, start_column=3, end_row=rr_, end_column=7)
r = r + 2 + len(meas) + 2

# retention targets
rs.cell(row=r, column=1, value="Retention target list (Active customers in the High tier)").font = f(bold=True, color=TEAL, size=11)
header(rs, r + 1, ["Measure", "Value", "Meaning"])
RT_ROW = r + 2
targets = [
    ("Active customers in High tier", f'=COUNTIFS({rng("Attrition_Flag")},"Active",{rng("Risk_Tier")},"High")', "#,##0", "Still customers today but they look like the ones who left."),
    ("Their 12-month spend", f'=SUMIFS({rng("Total_Trans_Amt")},{rng("Attrition_Flag")},"Active",{rng("Risk_Tier")},"High")', "#,##0", "Total_Trans_Amt added up for these customers."),
    ("Share of active customers", f'=B{RT_ROW}/COUNTIFS({rng("Attrition_Flag")},"Active")', "0.0%", "Number of targets / all Active customers."),
    ("Share of active 12-month spend", f'=B{RT_ROW + 1}/SUMIFS({rng("Total_Trans_Amt")},{rng("Attrition_Flag")},"Active")', "0.0%", "Their spend / spend of all Active customers."),
    ("Rows on Retention_Targets sheet", "=COUNTA(Retention_Targets!A5:A2000)", "#,##0", "Static export from scripts/clean_data.py. Should equal the first row; if it does not, thresholds changed and the list is out of date."),
]
for k, (a, b, fmt, c) in enumerate(targets):
    rr_ = RT_ROW + k
    rs.cell(row=rr_, column=1, value=a); rs.cell(row=rr_, column=2, value=b); rs.cell(row=rr_, column=3, value=c)
    for cc in (1, 2, 3):
        body(rs.cell(row=rr_, column=cc))
    rs.cell(row=rr_, column=2).number_format = fmt
    rs.merge_cells(start_row=rr_, start_column=3, end_row=rr_, end_column=7)
    rs.cell(row=rr_, column=3).alignment = Alignment(wrap_text=True, vertical="top")
rs.row_dimensions[RT_ROW + 4].height = 30
r = RT_ROW + len(targets) + 1
rs.cell(row=r, column=1, value=("Limits: thresholds were picked by looking at the data before the split, so the test group is a sanity check, not a fully blind test. "
                                "The data has no dates, so this shows who looks like a churner, not who will churn next month.")).font = f(italic=True, color=GREY, size=9)
for col, w in zip("ABCDEFG", [36, 13, 15, 11, 12, 17, 9]):
    rs.column_dimensions[col].width = w

# ============================ Retention_Targets (static) ============================
rt = wb.create_sheet("Retention_Targets")
title(rt, "Retention target list: Active customers in the High risk tier, largest 12-month spend first",
      "Static export written by scripts/clean_data.py with the default rules. Re-run the script after changing rules. Count check is on Risk_Summary.")
header(rt, 4, ["CLIENTNUM", "Customer_Age", "Card_Category", "Income_Category", "Total_Trans_Amt", "Total_Trans_Ct", "Total_Ct_Chng_Q4_Q1",
               "Months_Inactive_12_mon", "Contacts_Count_12_mon", "Total_Relationship_Count", "Total_Revolving_Bal", "Risk_Score"])
for i, row in enumerate(tgt.itertuples(index=False), start=5):
    for j, v in enumerate(row, start=1):
        rt.cell(row=i, column=j, value=v.item() if hasattr(v, "item") else v)
for i in range(1, 13):
    rt.column_dimensions[L(i)].width = 16
rt.row_dimensions[4].height = 44
rt.freeze_panes = "B5"
rt.auto_filter.ref = f"A4:L{4 + len(tgt)}"

# ============================ Data_Quality_Log ============================
dq = wb.create_sheet("Data_Quality_Log")
title(dq, "Data quality log", "Green counts are live formulas on Raw_Data. Blue counts come from scripts/clean_data.py.")
header(dq, 4, ["#", "Check on Raw_Data", "Result", "How it was counted", "What it means / what was done"])
RL = RAW_LAST
checks = [
    ("Rows in the file", f"=COUNTA(Raw_Data!A2:A{RL})", "formula", "10,127 customers, one row each."),
    ("Duplicate CLIENTNUM values", log["duplicate_clientnum"], "script", "No duplicates. Excel's Remove Duplicates would also find 0."),
    ("Blank cells in the 21 real columns", f"=COUNTBLANK(Raw_Data!A2:U{RL})", "formula", "No blanks. Missing information is hidden inside the text 'Unknown' instead (next 3 checks)."),
    ("Education_Level = Unknown", f'=COUNTIF(Raw_Data!F2:F{RL},"Unknown")', "formula", "Kept as its own category. 15% of customers."),
    ("Marital_Status = Unknown", f'=COUNTIF(Raw_Data!G2:G{RL},"Unknown")', "formula", "Kept as its own category. 7% of customers."),
    ("Income_Category = Unknown", f'=COUNTIF(Raw_Data!H2:H{RL},"Unknown")', "formula", "Kept as its own category. 11% of customers. Not guessed, because a guess would change the income results."),
    ("Credit_Limit - Revolving_Bal differs from Avg_Open_To_Buy", f"=SUMPRODUCT(--(ABS(Raw_Data!N2:N{RL}-Raw_Data!O2:O{RL}-Raw_Data!P2:P{RL})>0.5))", "formula", "Identity holds for every row."),
    ("Avg_Utilization_Ratio differs from Revolving_Bal / Credit_Limit", f"=SUMPRODUCT(--(ABS(Raw_Data!O2:O{RL}/Raw_Data!N2:N{RL}-Raw_Data!U2:U{RL})>0.001))", "formula", "Identity holds for every row."),
    ("Customer_Age outside 18-100", f'=COUNTIF(Raw_Data!C2:C{RL},"<18")+COUNTIF(Raw_Data!C2:C{RL},">100")', "formula", "Ages run 26 to 73."),
    ("Attrition_Flag values other than the 2 expected", f'=ROWS(Raw_Data!B2:B{RL})-COUNTIF(Raw_Data!B2:B{RL},"Attrited Customer")-COUNTIF(Raw_Data!B2:B{RL},"Existing Customer")', "formula", "Relabelled to Churned and Active."),
    ("Extra 'Naive_Bayes_Classifier...' columns", log["naive_bayes_columns_dropped"], "script", "Model output columns added by the dataset publisher, not customer data. Dropped (they would leak the answer)."),
    ("Customers with zero Total_Revolving_Bal", f'=COUNTIF(Raw_Data!O2:O{RL},0)', "formula", "Real behaviour, not an error: they pay the card off every month. Used as a risk signal."),
]
for i, (what, val, how, note) in enumerate(checks, start=1):
    r = 4 + i
    dq.cell(row=r, column=1, value=i); dq.cell(row=r, column=2, value=what)
    c = dq.cell(row=r, column=3, value=val); c.number_format = "#,##0"
    c.font = f(bold=True, color=("006100" if how == "formula" else "0000FF"))
    dq.cell(row=r, column=4, value="Excel formula on Raw_Data" if how == "formula" else "scripts/clean_data.py")
    dq.cell(row=r, column=5, value=note)
    for cc in range(1, 6):
        cell = dq.cell(row=r, column=cc)
        if cc != 3:
            cell.font = f()
        cell.border = box
        cell.alignment = Alignment(wrap_text=True, vertical="top", horizontal="center" if cc in (1, 3) else "left")
    dq.row_dimensions[r].height = 32
for col, w in zip("ABCDE", [5, 52, 10, 26, 90]):
    dq.column_dimensions[col].width = w

# ============================ About ============================
ab = wb.create_sheet("About")
ab.sheet_view.showGridLines = False
ab.column_dimensions["A"].width = 3; ab.column_dimensions["B"].width = 28; ab.column_dimensions["C"].width = 110
ab["B2"] = "Credit card customer churn analysis"; ab["B2"].font = f(bold=True, size=16, color=NAVY)
ab["B3"] = ("Public Kaggle dataset 'Credit Card customers' (BankChurners.csv, 10,127 customers). Source: Sakshi Goyal, Kaggle; copy on Zenodo "
            "(record 4322342). It is a bank's data, not American Express data.")
ab["B3"].font = f(italic=True, color=GREY)
rows = [
    ("Churn", "Attrition_Flag = Attrited Customer (relabelled Churned): the customer closed the credit card account. 1,627 of 10,127 = 16.07%."),
    ("Annual spend", "Total_Trans_Amt: total transaction amount in the last 12 months. The file gives no currency, so plain numbers are shown."),
    ("Risk score", "0-100 points from 6 behaviour rules on the Risk_Rules sheet. High >= 50, Medium 30-49, Low < 30."),
    ("Test group", "A random 30% of customers (fixed seed 7) used only to check how the score behaves on customers that did not shape it."),
    ("Retention targets", "Customers still Active whose score puts them in the High tier."),
    ("Dashboard filters", "Three drop-down filters (yellow cells) drive the KPI cards. Charts show all customers."),
]
for i, (k, v) in enumerate(rows):
    ab.cell(row=5 + i, column=2, value=k).font = f(bold=True)
    c = ab.cell(row=5 + i, column=3, value=v); c.font = f(); c.alignment = Alignment(wrap_text=True, vertical="top")
    ab.row_dimensions[5 + i].height = 30
ab["B12"] = "Sheets"; ab["B12"].font = f(bold=True, color=TEAL, size=12)
sheets_doc = [
    ("Dashboard", "KPI cards with filters, live insights, four charts."),
    ("Risk_Rules", "Every threshold and point value (inputs, blue)."),
    ("Segments", "Churn by card, income, age, spend tier, gender and education."),
    ("Behaviour_Drivers", "Churn by transactions, change in activity, contacts, inactive months, products, balance."),
    ("Risk_Summary", "Tier results on all / train / test customers, precision, recall, lift, retention target totals."),
    ("Retention_Targets", "Static list of Active customers in the High tier."),
    ("Data_Quality_Log", "Checks on the raw file with live formulas."),
    ("Customer_Data", "Cleaned customers (columns A-V values; W-AA formulas)."),
    ("Raw_Data", "The file exactly as downloaded."),
]
for i, (k, v) in enumerate(sheets_doc):
    ab.cell(row=13 + i, column=2, value=k).font = f(bold=True)
    ab.cell(row=13 + i, column=3, value=v).font = f()
ab["B24"] = "Limits"; ab["B24"].font = f(bold=True, color=TEAL, size=12)
lim = [
    "One snapshot, no dates: it shows who looks like a churner, not who will churn next month, and falling activity may be caused by leaving.",
    "Risk rules were chosen by looking at this data. The test group is a sanity check, not a fully blind test.",
    "No cost or revenue per customer is given, so 'spend at risk' uses 12-month transaction amount, not profit.",
    "Cleaning (dropping columns, relabelling, split) is done by scripts/clean_data.py. Every analysis number in this file is an Excel formula.",
]
for i, t in enumerate(lim):
    c = ab.cell(row=25 + i, column=2, value=t); c.font = f(); ab.merge_cells(start_row=25 + i, start_column=2, end_row=25 + i, end_column=3)

# ============================ Dashboard ============================
db = wb.create_sheet("Dashboard")
db.sheet_view.showGridLines = False
db.column_dimensions["A"].width = 2
for c in "BCDEFGHIJKLM":
    db.column_dimensions[c].width = 13
db.column_dimensions["N"].width = 2
for r in range(1, 62):
    for c in range(1, 15):
        db.cell(row=r, column=c).fill = PatternFill("solid", fgColor="F5F8FB")
db["B1"] = "Credit card customer churn dashboard"; db["B1"].font = f(bold=True, size=20, color=NAVY)
db.row_dimensions[1].height = 34
db["B2"] = "Public Kaggle dataset, 10,127 customers. Cards respond to the three filters; charts show all customers."
db["B2"].font = f(italic=True, color=GREY, size=9)

filters = [("B4", "Card", "C4", "All", '"All,Blue,Silver,Gold,Platinum"'),
           ("E4", "Income", "F4", "All", '"All,Less than $40K,$40K - $60K,$60K - $80K,$80K - $120K,$120K +,Unknown"'),
           ("I4", "Age group", "J4", "All", '"All,Under 35,35-44,45-54,55-64,65+"')]
for lab_ref, lab, ref, val, lst in filters:
    db[lab_ref] = lab; db[lab_ref].font = f(bold=True, color=NAVY)
    db[ref] = val; db[ref].font = f(bold=True, color="0000FF"); db[ref].fill = PatternFill("solid", fgColor="FFF9DB")
    db[ref].border = box; db[ref].alignment = Alignment(horizontal="center")
    dv = DataValidation(type="list", formula1=lst, allow_blank=False); db.add_data_validation(dv); dv.add(ref)
db.merge_cells("C4:D4"); db.merge_cells("F4:H4"); db.merge_cells("J4:K4")
db["L4"] = "Yellow = drop-down"; db["L4"].font = f(italic=True, color=GREY, size=8)
db["P3"] = "Filter helpers"; db["P3"].font = f(size=8, color="9AA7AD")
db["P4"] = '=IF($C$4="All","*",$C$4)'; db["P5"] = '=IF($F$4="All","*",$F$4)'; db["P6"] = '=IF($J$4="All","*",$J$4)'
for ref in ("P4", "P5", "P6"):
    db[ref].font = f(size=8, color="9AA7AD")
FC = f'{rng("Card_Category")},$P$4,{rng("Income_Category")},$P$5,{rng("Age_Group")},$P$6'
cust_f = f"COUNTIFS({FC})"
churn_f = f'COUNTIFS({FC},{rng("Attrition_Flag")},"Churned")'
tgt_f = f'COUNTIFS({FC},{rng("Attrition_Flag")},"Active",{rng("Risk_Tier")},"High")'
cards = [
    ("CUSTOMERS", f"={cust_f}", "#,##0", NAVY, "in the selection"),
    ("CHURNED", f"={churn_f}", "#,##0", RED, "closed their account"),
    ("CHURN RATE", f"=IFERROR({churn_f}/{cust_f},0)", "0.0%", "9E2A2B", "churned / customers"),
    ("AVG ANNUAL SPEND", f'=IFERROR(AVERAGEIFS({rng("Total_Trans_Amt")},{FC}),0)', "#,##0", BLUE, "per customer, 12 months"),
    ("HIGH-RISK ACTIVE", f"={tgt_f}", "#,##0", "8E6C1F", "retention targets"),
    ("THEIR SHARE OF SPEND", f'=IFERROR(SUMIFS({rng("Total_Trans_Amt")},{FC},{rng("Attrition_Flag")},"Active",{rng("Risk_Tier")},"High")/SUMIFS({rng("Total_Trans_Amt")},{FC},{rng("Attrition_Flag")},"Active"),0)', "0.0%", TEAL, "of Active customers' spend"),
]
for k, (label, formula, fmt, color, sub) in enumerate(cards):
    c1 = 2 + 2 * k
    for r in (6, 7, 8):
        db.merge_cells(start_row=r, start_column=c1, end_row=r, end_column=c1 + 1)
        for cc in (c1, c1 + 1):
            db.cell(row=r, column=cc).fill = PatternFill("solid", fgColor=color)
    db.cell(row=6, column=c1, value=label).font = f(bold=True, size=9, color="FFFFFF")
    v = db.cell(row=7, column=c1, value=formula); v.font = f(bold=True, size=22, color="FFFFFF"); v.number_format = fmt
    db.cell(row=8, column=c1, value=sub).font = f(size=8, color="FFFFFF")
    for r in (6, 7, 8):
        db.cell(row=r, column=c1).alignment = Alignment(horizontal="center", vertical="center")
db.row_dimensions[6].height = 18; db.row_dimensions[7].height = 36; db.row_dimensions[8].height = 16

cf, cl_, ct_ = SEG["Card_Category"]
inf, inl, int_ = SEG["Income_Category"]
tf_all, tt_all = RS["All customers"]
tf_test, tt_test = RS["Test (30%)"]
cf_ct, cl_ct, _ = BEH["ct"]
db["B10"] = "What the data says (updates with the data)"; db["B10"].font = f(bold=True, color=TEAL, size=11)
top_card = f"INDEX(Segments!$A${cf}:$A${cl_},MATCH(MAX(Segments!$E${cf}:$E${cl_}),Segments!$E${cf}:$E${cl_},0))"
ins = [
    f'="Overall churn is "&TEXT(Segments!$E${ct_},"0.0%")&". Highest card category: "&{top_card}&" at "&TEXT(MAX(Segments!$E${cf}:$E${cl_}),"0.0%")&" (only "&TEXT(INDEX(Segments!$B${cf}:$B${cl_},MATCH(MAX(Segments!$E${cf}:$E${cl_}),Segments!$E${cf}:$E${cl_},0)),"#,##0")&" customers). Blue, "&TEXT(Segments!$C${cf},"0%")&" of customers, is "&TEXT(Segments!$E${cf},"0.0%")&"."',
    f'="High risk tier: "&TEXT(Risk_Summary!$C${tf_all},"0%")&" of customers, "&TEXT(Risk_Summary!$E${tf_all},"0%")&" of them churned, holding "&TEXT(Risk_Summary!$F${tf_all},"0%")&" of all churners ("&TEXT(Risk_Summary!$G${tf_all},"0.0")&"x lift)."',
    f'="On the 30% test group the High tier still shows "&TEXT(Risk_Summary!$E${tf_test},"0%")&" churn and catches "&TEXT(Risk_Summary!$F${tf_test},"0%")&" of churners."',
    f'="Customers with 41-50 transactions churn at "&TEXT(Behaviour_Drivers!$F${cf_ct + 2},"0%")&", versus "&TEXT(Behaviour_Drivers!$F${cf_ct + 5},"0%")&" at 71-80."',
]
for i, t in enumerate(ins):
    db.cell(row=11 + i, column=2, value=t).font = f(size=10, color=NAVY)


def style_chart(ch, title_text, w=15.6, h=7.4):
    ch.title = title_text
    ch.width, ch.height = w, h
    ch.roundedCorners = False
    ch.legend = None


def labels(ch, fmt="0.0%"):
    ch.dataLabels = DataLabelList()
    ch.dataLabels.showVal = True
    ch.dataLabels.showSerName = False; ch.dataLabels.showCatName = False; ch.dataLabels.showLegendKey = False
    ch.dataLabels.numFmt = fmt


b1 = BarChart(); b1.type = "col"
b1.add_data(Reference(sg, min_col=5, min_row=cf - 1, max_row=cl_), titles_from_data=True)
b1.set_categories(Reference(sg, min_col=1, min_row=cf, max_row=cl_))
style_chart(b1, "Churn rate by card category (Platinum = 20 customers)"); labels(b1)
b1.y_axis.numFmt = "0%"; b1.x_axis.delete = False; b1.y_axis.delete = False; b1.y_axis.scaling.min = 0
b1.series[0].graphicalProperties.solidFill = BLUE
db.add_chart(b1, "B16")

b2 = BarChart(); b2.type = "col"
b2.add_data(Reference(sg, min_col=5, min_row=inf - 1, max_row=inl), titles_from_data=True)
b2.set_categories(Reference(sg, min_col=1, min_row=inf, max_row=inl))
style_chart(b2, "Churn rate by income category"); labels(b2)
b2.y_axis.numFmt = "0%"; b2.x_axis.delete = False; b2.y_axis.delete = False; b2.y_axis.scaling.min = 0
b2.series[0].graphicalProperties.solidFill = BLUE
db.add_chart(b2, "H16")

b3 = BarChart(); b3.type = "col"
b3.add_data(Reference(bd, min_col=6, min_row=cf_ct - 1, max_row=cl_ct), titles_from_data=True)
b3.set_categories(Reference(bd, min_col=1, min_row=cf_ct, max_row=cl_ct))
style_chart(b3, "Churn rate by transactions in 12 months"); labels(b3, "0%")
b3.y_axis.numFmt = "0%"; b3.x_axis.delete = False; b3.y_axis.delete = False; b3.y_axis.scaling.min = 0
b3.x_axis.title = "Number of transactions"
b3.series[0].graphicalProperties.solidFill = RED
db.add_chart(b3, "B32")

b4 = BarChart(); b4.type = "col"
b4.add_data(Reference(rs, min_col=5, min_row=tf_all - 1, max_row=tf_all + 2), titles_from_data=True)
b4.set_categories(Reference(rs, min_col=1, min_row=tf_all, max_row=tf_all + 2))
style_chart(b4, "Churn rate by risk tier (all customers)"); labels(b4)
b4.y_axis.numFmt = "0%"; b4.x_axis.delete = False; b4.y_axis.delete = False; b4.y_axis.scaling.min = 0
b4.series[0].graphicalProperties.solidFill = RED
db.add_chart(b4, "H32")

db["B48"] = "Rules and definitions: Risk_Rules and About sheets. Raw file checks: Data_Quality_Log."
db["B48"].font = f(italic=True, color=GREY, size=9)
db.page_setup.orientation = "landscape"; db.page_setup.fitToWidth = 1; db.page_setup.fitToHeight = 1
db.sheet_properties.pageSetUpPr.fitToPage = True
db.print_area = "A1:N49"

order = ["Dashboard", "About", "Risk_Rules", "Segments", "Behaviour_Drivers", "Risk_Summary", "Retention_Targets",
         "Data_Quality_Log", "Customer_Data", "Raw_Data"]
wb._sheets = [wb[n] for n in order]
wb.active = 0
for ws in wb.worksheets:
    ws.sheet_view.tabSelected = (ws.title == "Dashboard")
for name, color in [("Dashboard", NAVY), ("About", GREY), ("Risk_Rules", "C9A227"), ("Customer_Data", TEAL), ("Raw_Data", "999999")]:
    wb[name].sheet_properties.tabColor = color
wb.calculation.fullCalcOnLoad = True
wb.save(OUT)
print("saved", OUT)
