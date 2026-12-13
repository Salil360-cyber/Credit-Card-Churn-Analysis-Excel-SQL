-- 06_risk_scoring.sql : rule-based churn risk score (0-100). Same rules as the Excel Risk_Rules sheet.
-- All thresholds and points sit in ONE row of risk_params, so changing a rule means updating one value.

CREATE TABLE risk_params (
    ct_t1 INT, ct_p1 INT, ct_t2 INT, ct_p2 INT,                         -- transactions: <= t1 -> p1, <= t2 -> p2
    chg_t1 NUMERIC, chg_p1 INT, chg_t2 NUMERIC, chg_p2 INT,             -- Q4/Q1 change: < t1 -> p1, < t2 -> p2
    zero_bal_p INT,                                                     -- revolving balance = 0
    rel_t1 INT, rel_p1 INT, rel_t2 INT, rel_p2 INT,                     -- products: <= t1 -> p1, = t2 -> p2
    con_t1 INT, con_p1 INT, con_t2 INT, con_p2 INT,                     -- contacts: >= t1 -> p1, = t2 -> p2
    inact_t INT, inact_p INT,                                           -- inactive months >= t -> p
    tier_high INT, tier_med INT,                                        -- score cut-offs
    spend_med INT, spend_high INT, spend_prem INT                       -- spend tier cut-offs
);
INSERT INTO risk_params VALUES (55, 30, 65, 10,  0.5, 25, 0.7, 10,  15,  2, 10, 3, 4,  5, 15, 4, 8,  3, 5,  50, 30,  2500, 5000, 10000);

CREATE VIEW v_customer_features AS
SELECT c.*,
       CASE WHEN customer_age < 35 THEN 'Under 35' WHEN customer_age < 45 THEN '35-44' WHEN customer_age < 55 THEN '45-54'
            WHEN customer_age < 65 THEN '55-64' ELSE '65+' END                                   AS age_group,
       CASE WHEN total_trans_amt < p.spend_med THEN 'Low' WHEN total_trans_amt < p.spend_high THEN 'Medium'
            WHEN total_trans_amt < p.spend_prem THEN 'High' ELSE 'Premium' END                   AS spend_tier,
       -- points per rule, kept as separate columns so the score can be explained
       CASE WHEN total_trans_ct <= p.ct_t1 THEN p.ct_p1 WHEN total_trans_ct <= p.ct_t2 THEN p.ct_p2 ELSE 0 END           AS pts_transactions,
       CASE WHEN total_ct_chng_q4_q1 < p.chg_t1 THEN p.chg_p1 WHEN total_ct_chng_q4_q1 < p.chg_t2 THEN p.chg_p2 ELSE 0 END AS pts_activity_drop,
       CASE WHEN total_revolving_bal = 0 THEN p.zero_bal_p ELSE 0 END                                                    AS pts_zero_balance,
       CASE WHEN total_relationship_count <= p.rel_t1 THEN p.rel_p1 WHEN total_relationship_count = p.rel_t2 THEN p.rel_p2 ELSE 0 END AS pts_few_products,
       CASE WHEN contacts_count_12_mon >= p.con_t1 THEN p.con_p1 WHEN contacts_count_12_mon = p.con_t2 THEN p.con_p2 ELSE 0 END      AS pts_contacts,
       CASE WHEN months_inactive_12_mon >= p.inact_t THEN p.inact_p ELSE 0 END                                           AS pts_inactive
FROM customers c
CROSS JOIN risk_params p;

CREATE VIEW v_risk_scorecard AS
SELECT f.clientnum, f.attrition_flag, f.dataset_split, f.card_category, f.income_category, f.customer_age,
       f.total_trans_amt, f.total_trans_ct, f.total_ct_chng_q4_q1, f.total_revolving_bal,
       f.total_relationship_count, f.contacts_count_12_mon, f.months_inactive_12_mon,
       f.age_group, f.spend_tier,
       (f.pts_transactions + f.pts_activity_drop + f.pts_zero_balance + f.pts_few_products + f.pts_contacts + f.pts_inactive) AS risk_score,
       CASE WHEN (f.pts_transactions + f.pts_activity_drop + f.pts_zero_balance + f.pts_few_products + f.pts_contacts + f.pts_inactive) >= p.tier_high THEN 'High'
            WHEN (f.pts_transactions + f.pts_activity_drop + f.pts_zero_balance + f.pts_few_products + f.pts_contacts + f.pts_inactive) >= p.tier_med  THEN 'Medium'
            ELSE 'Low' END AS risk_tier,
       CONCAT_WS('; ',
           CASE WHEN f.pts_transactions  > 0 THEN f.total_trans_ct || ' transactions in 12 months' END,
           CASE WHEN f.pts_activity_drop > 0 THEN 'activity at ' || f.total_ct_chng_q4_q1 || 'x of Q1' END,
           CASE WHEN f.pts_zero_balance  > 0 THEN 'no revolving balance' END,
           CASE WHEN f.pts_few_products  > 0 THEN f.total_relationship_count || ' product(s)' END,
           CASE WHEN f.pts_contacts      > 0 THEN f.contacts_count_12_mon || ' contacts with the bank' END,
           CASE WHEN f.pts_inactive      > 0 THEN f.months_inactive_12_mon || ' inactive months' END) AS risk_reasons
FROM v_customer_features f
CROSS JOIN risk_params p;

-- Active customers in the High tier, largest spend first
CREATE VIEW v_retention_targets AS
SELECT clientnum, card_category, income_category, customer_age, total_trans_amt, total_trans_ct,
       total_ct_chng_q4_q1, risk_score, risk_reasons
FROM v_risk_scorecard
WHERE attrition_flag = 'Active' AND risk_tier = 'High'
ORDER BY total_trans_amt DESC, clientnum;

-- Result 1: tier counts
SELECT risk_tier, COUNT(*) AS customers,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1) AS pct_of_customers
FROM v_risk_scorecard
GROUP BY risk_tier
ORDER BY CASE risk_tier WHEN 'High' THEN 1 WHEN 'Medium' THEN 2 ELSE 3 END;

-- Result 2: the 10 highest-spending retention targets with their reasons
SELECT clientnum, card_category, total_trans_amt, risk_score, risk_reasons
FROM v_retention_targets
LIMIT 10;
