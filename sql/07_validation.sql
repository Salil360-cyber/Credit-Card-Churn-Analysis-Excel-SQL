-- 07_validation.sql : does the score work, and does SQL agree with the Python / Excel version?

-- V1. Tier table on all customers, then the Train (70%) and Test (30%) groups.
-- Lift = churn rate in tier / overall churn rate of that group.
WITH t AS (
    SELECT COALESCE(dataset_split, 'All') AS grp, risk_tier,
           COUNT(*) AS customers,
           COUNT(*) FILTER (WHERE attrition_flag = 'Churned') AS churned
    FROM v_risk_scorecard
    GROUP BY GROUPING SETS ((dataset_split, risk_tier), (risk_tier))
)
SELECT grp, risk_tier, customers, churned,
       ROUND(100.0 * churned / customers, 1)                                         AS churn_rate_pct,
       ROUND(100.0 * churned / SUM(churned) OVER (PARTITION BY grp), 1)              AS pct_of_all_churners,
       ROUND((churned::NUMERIC / customers) / (SUM(churned) OVER (PARTITION BY grp)::NUMERIC / SUM(customers) OVER (PARTITION BY grp)), 2) AS lift
FROM t
ORDER BY CASE grp WHEN 'All' THEN 1 WHEN 'Train' THEN 2 ELSE 3 END,
         CASE risk_tier WHEN 'High' THEN 1 WHEN 'Medium' THEN 2 ELSE 3 END;

-- V2. High tier read as a churn alert on the Test group: precision, recall, lift.
SELECT COUNT(*) FILTER (WHERE risk_tier = 'High')                                              AS flagged_high,
       COUNT(*) FILTER (WHERE risk_tier = 'High' AND attrition_flag = 'Churned')               AS true_churners_flagged,
       ROUND(100.0 * COUNT(*) FILTER (WHERE risk_tier = 'High' AND attrition_flag = 'Churned')
             / COUNT(*) FILTER (WHERE risk_tier = 'High'), 1)                                  AS precision_pct,
       ROUND(100.0 * COUNT(*) FILTER (WHERE risk_tier = 'High' AND attrition_flag = 'Churned')
             / COUNT(*) FILTER (WHERE attrition_flag = 'Churned'), 1)                          AS recall_pct,
       ROUND(100.0 * COUNT(*) FILTER (WHERE attrition_flag = 'Churned') / COUNT(*), 1)         AS baseline_churn_rate_pct
FROM v_risk_scorecard
WHERE dataset_split = 'Test';

-- V3. Gains table: sort customers by risk score and cut into 10 equal groups (decile 1 = riskiest).
-- If the score works, decile 1 should hold far more than 10% of the churners.
WITH d AS (
    SELECT attrition_flag,
           NTILE(10) OVER (ORDER BY risk_score DESC, total_trans_ct, clientnum) AS risk_decile
    FROM v_risk_scorecard
), g AS (
    SELECT risk_decile, COUNT(*) AS customers,
           COUNT(*) FILTER (WHERE attrition_flag = 'Churned') AS churned
    FROM d
    GROUP BY risk_decile
)
SELECT risk_decile, customers, churned,
       ROUND(100.0 * churned / customers, 1) AS churn_rate_pct,
       ROUND(100.0 * SUM(churned) OVER (ORDER BY risk_decile) / SUM(churned) OVER (), 1) AS cumulative_pct_of_churners
FROM g
ORDER BY risk_decile;

-- V4. SQL vs Python: the SQL view must give exactly the same age group, spend tier, score and tier as scripts/clean_data.py.
SELECT COUNT(*) FILTER (WHERE v.age_group  <> s.age_group)  AS age_group_mismatches,
       COUNT(*) FILTER (WHERE v.spend_tier <> s.spend_tier) AS spend_tier_mismatches,
       COUNT(*) FILTER (WHERE v.risk_score <> s.risk_score) AS risk_score_mismatches,
       COUNT(*) FILTER (WHERE v.risk_tier  <> s.risk_tier)  AS risk_tier_mismatches,
       CASE WHEN COUNT(*) FILTER (WHERE v.age_group <> s.age_group OR v.spend_tier <> s.spend_tier
                                     OR v.risk_score <> s.risk_score OR v.risk_tier <> s.risk_tier) = 0
            THEN 'PASS' ELSE 'FAIL' END AS result
FROM v_risk_scorecard v
JOIN stg_cleaned s USING (clientnum);

-- V5. Retention targets: how many, and how much of the Active customers' spend they represent.
SELECT COUNT(*)                                                        AS active_high_risk_customers,
       SUM(total_trans_amt)                                            AS their_annual_spend,
       ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM customers WHERE attrition_flag = 'Active'), 1) AS pct_of_active_customers,
       ROUND(100.0 * SUM(total_trans_amt) / (SELECT SUM(total_trans_amt) FROM customers WHERE attrition_flag = 'Active'), 1) AS pct_of_active_spend
FROM v_retention_targets;
