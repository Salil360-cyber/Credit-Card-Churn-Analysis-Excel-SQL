# Power BI version (build steps)

The `.pbix` file is **not** included: Power BI Desktop files have to be made in Power BI Desktop (Windows). This guide lets you
rebuild the same report from `data/cleaned_data.csv` in about an hour. The "expected value" next to each measure is what the
Excel workbook and the SQL project give, so you can check your own report against them.

I wrote the DAX below but did not run it in Power BI. If a number differs from the expected value, the expected value is right
and the measure needs fixing.

## 1. Load the data

1. Power BI Desktop -> Get data -> Text/CSV -> `data/cleaned_data.csv` -> **Transform Data**.
2. Check types: `CLIENTNUM` = Text (it is an ID, not a number to add up), `Credit_Limit`, `Avg_Open_To_Buy`, `Total_Amt_Chng_Q4_Q1`,
   `Total_Ct_Chng_Q4_Q1`, `Avg_Utilization_Ratio` = Decimal number, all other numeric columns = Whole number.
3. Rename the query to `customers`. Close & Apply. Expected: **10,127 rows, 26 columns**.

The file already contains `Age_Group`, `Spend_Tier`, `Risk_Score`, `Risk_Tier` and `Dataset_Split`, made by `scripts/clean_data.py`
(the same rules as the Excel workbook and the SQL project).

## 2. Sort columns (so charts show High, Medium, Low in the right order)

In Data view add two calculated columns, then select the text column -> Column tools -> **Sort by column**:

```DAX
Risk Tier Order = SWITCH(customers[Risk_Tier], "High", 1, "Medium", 2, 3)

Income Order =
SWITCH(customers[Income_Category],
    "Less than $40K", 1, "$40K - $60K", 2, "$60K - $80K", 3, "$80K - $120K", 4, "$120K +", 5, 6)

Age Order = SWITCH(customers[Age_Group], "Under 35", 1, "35-44", 2, "45-54", 3, "55-64", 4, 5)

Transaction Band =
SWITCH(TRUE(),
    customers[Total_Trans_Ct] <= 30, "10-30",
    customers[Total_Trans_Ct] <= 40, "31-40",
    customers[Total_Trans_Ct] <= 50, "41-50",
    customers[Total_Trans_Ct] <= 60, "51-60",
    customers[Total_Trans_Ct] <= 70, "61-70",
    customers[Total_Trans_Ct] <= 80, "71-80",
    customers[Total_Trans_Ct] <= 100, "81-100",
    "101+")

Transaction Band Order =
SWITCH(customers[Transaction Band], "10-30", 1, "31-40", 2, "41-50", 3, "51-60", 4, "61-70", 5, "71-80", 6, "81-100", 7, 8)
```

Sort `Risk_Tier` by `Risk Tier Order`, `Income_Category` by `Income Order`, `Age_Group` by `Age Order`, `Transaction Band` by `Transaction Band Order`.

## 3. Measures

Create a table for measures: Home -> Enter data -> name it `_Measures`, then add each measure there.

| Measure | DAX | Expected value (no filters) |
|---|---|---|
| Total Customers | `COUNTROWS(customers)` | 10,127 |
| Churned Customers | `CALCULATE([Total Customers], customers[Attrition_Flag] = "Churned")` | 1,627 |
| Active Customers | `CALCULATE([Total Customers], customers[Attrition_Flag] = "Active")` | 8,500 |
| Churn Rate | `DIVIDE([Churned Customers], [Total Customers])` | 16.07% |
| Avg Annual Spend | `AVERAGE(customers[Total_Trans_Amt])` | 4,404 |
| High Risk Active | `CALCULATE([Total Customers], customers[Attrition_Flag] = "Active", customers[Risk_Tier] = "High")` | 754 |
| High Risk Active Spend | `CALCULATE(SUM(customers[Total_Trans_Amt]), customers[Attrition_Flag] = "Active", customers[Risk_Tier] = "High")` | 1,364,720 |
| High Risk Share of Active Spend | `DIVIDE([High Risk Active Spend], CALCULATE(SUM(customers[Total_Trans_Amt]), customers[Attrition_Flag] = "Active"))` | 3.4% |
| Share of All Churners | `DIVIDE([Churned Customers], CALCULATE([Churned Customers], ALL(customers)))` | 100% (High tier: 69.5%) |
| Lift | `DIVIDE([Churn Rate], CALCULATE([Churn Rate], ALL(customers)))` | 1.0 (High tier: 3.73) |

Format Churn Rate, Share and Lift as percentage / decimal as shown. Put `DIVIDE` (not `/`) in every ratio: it returns blank instead of an error when the bottom is 0.

## 4. Pages

**Page 1: Overview**
- Cards: Total Customers, Churned Customers, Churn Rate, Avg Annual Spend, High Risk Active.
- Clustered column: `Card_Category` x Churn Rate. Add the customer count in the tooltip (Platinum has only 20 customers).
- Clustered column: `Income_Category` x Churn Rate.
- Slicers (dropdown style): `Card_Category`, `Income_Category`, `Age_Group`.

**Page 2: What drives churn**
- Column: `Transaction Band` x Churn Rate. Expected: 29%, 33%, 48%, 22%, 8%, 4%, 2%, 0%.
- Column: `Contacts_Count_12_mon` x Churn Rate. Expected: 1.8% at 0 contacts rising to 100% at 6 contacts.
- Column: `Total_Relationship_Count` x Churn Rate.
- Column: balance group (create `Balance Group = IF(customers[Total_Revolving_Bal] = 0, "Zero balance", "Has balance")`) x Churn Rate. Expected: 36.2% vs 9.6%.

**Page 3: Risk tiers and retention list**
- Column: `Risk_Tier` x Churn Rate. Expected: High 60.0%, Medium 13.4%, Low 2.8%.
- Matrix: rows `Risk_Tier`, columns `Dataset_Split`, values Churn Rate. Expected Test column: 60.3%, 14.4%, 2.4%.
- Table: filter `Attrition_Flag` = Active and `Risk_Tier` = High (754 rows). Columns: `CLIENTNUM`, `Card_Category`, `Total_Trans_Amt`, `Total_Trans_Ct`, `Total_Ct_Chng_Q4_Q1`, `Risk_Score`. Sort by `Total_Trans_Amt` descending.
- Text box with the limits: one snapshot, no dates, risk rules chosen on this data.

## 5. Check before you share

- Every expected value above matches with no filters selected.
- Select Card = Blue + Income = `$60K - $80K` + Age = `45-54`: Total Customers 523, Churned 59, Churn Rate 11.3%.
