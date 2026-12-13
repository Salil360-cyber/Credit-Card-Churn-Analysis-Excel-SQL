-- 05_advanced_analysis.sql : CTEs and window functions (RANK, ROW_NUMBER, NTILE, LAG, running SUM, AVG OVER, PERCENT_RANK).

-- A1. Spend deciles (NTILE): do the lowest-spending deciles churn more? Decile 1 = lowest spend.
WITH d AS (
    SELECT attrition_flag, total_trans_amt,
           NTILE(10) OVER (ORDER BY total_trans_amt, clientnum) AS spend_decile
    FROM customers
)
SELECT spend_decile, COUNT(*) AS customers, MIN(total_trans_amt) AS min_spend, MAX(total_trans_amt) AS max_spend,
       ROUND(100.0 * COUNT(*) FILTER (WHERE attrition_flag = 'Churned') / COUNT(*), 1) AS churn_rate_pct
FROM d
GROUP BY spend_decile
ORDER BY spend_decile;

-- A2. Top 3 Active customers by spend inside each card category (ROW_NUMBER with PARTITION BY).
WITH ranked AS (
    SELECT card_category, clientnum, total_trans_amt, total_trans_ct,
           ROW_NUMBER() OVER (PARTITION BY card_category ORDER BY total_trans_amt DESC, clientnum) AS rn
    FROM customers
    WHERE attrition_flag = 'Active'
)
SELECT card_category, rn AS rank_in_card, clientnum, total_trans_amt, total_trans_ct
FROM ranked
WHERE rn <= 3
ORDER BY card_category, rn;

-- A3. RANK vs ROW_NUMBER: ties in transaction count among Platinum customers (RANK leaves gaps, ROW_NUMBER does not).
SELECT clientnum, total_trans_ct,
       RANK()       OVER (ORDER BY total_trans_ct DESC) AS rank_with_gaps,
       DENSE_RANK() OVER (ORDER BY total_trans_ct DESC) AS dense_rank,
       ROW_NUMBER() OVER (ORDER BY total_trans_ct DESC, clientnum) AS row_number
FROM customers
WHERE card_category = 'Platinum'
ORDER BY total_trans_ct DESC, clientnum;

-- A4. LAG: how much does churn rate jump from one transaction band to the next?
WITH bands AS (
    SELECT (total_trans_ct / 10) * 10 AS band_start,
           COUNT(*) AS customers,
           100.0 * COUNT(*) FILTER (WHERE attrition_flag = 'Churned') / COUNT(*) AS churn_rate
    FROM customers
    GROUP BY 1
)
SELECT band_start || '-' || (band_start + 9) AS transactions, customers,
       ROUND(churn_rate, 1) AS churn_rate_pct,
       ROUND(churn_rate - LAG(churn_rate) OVER (ORDER BY band_start), 1) AS change_vs_previous_band
FROM bands
ORDER BY band_start;

-- A5. Running total: cumulative share of all churners as transaction count rises (lowest-activity customers first).
WITH bands AS (
    SELECT (total_trans_ct / 10) * 10 AS band_start,
           COUNT(*) AS customers,
           COUNT(*) FILTER (WHERE attrition_flag = 'Churned') AS churned
    FROM customers
    GROUP BY 1
)
SELECT band_start || '-' || (band_start + 9) AS transactions, customers, churned,
       SUM(churned)   OVER (ORDER BY band_start) AS cumulative_churned,
       ROUND(100.0 * SUM(churned)   OVER (ORDER BY band_start) / SUM(churned)   OVER (), 1) AS cum_pct_of_churners,
       ROUND(100.0 * SUM(customers) OVER (ORDER BY band_start) / SUM(customers) OVER (), 1) AS cum_pct_of_customers
FROM bands
ORDER BY band_start;

-- A6. Each customer's spend against the average of their own card category (AVG OVER PARTITION), then churn by above/below.
WITH x AS (
    SELECT clientnum, card_category, attrition_flag, total_trans_amt,
           AVG(total_trans_amt) OVER (PARTITION BY card_category) AS card_avg_spend
    FROM customers
)
SELECT card_category,
       CASE WHEN total_trans_amt >= card_avg_spend THEN 'at or above card average' ELSE 'below card average' END AS vs_card_average,
       COUNT(*) AS customers,
       ROUND(100.0 * COUNT(*) FILTER (WHERE attrition_flag = 'Churned') / COUNT(*), 1) AS churn_rate_pct
FROM x
GROUP BY card_category, 2
ORDER BY card_category, 2;

-- A7. PERCENT_RANK: where do churned customers sit in the distribution of transaction counts? (0 = fewest, 1 = most)
WITH p AS (
    SELECT attrition_flag, PERCENT_RANK() OVER (ORDER BY total_trans_ct) AS pr
    FROM customers
)
SELECT attrition_flag, COUNT(*) AS customers,
       ROUND(AVG(pr)::NUMERIC, 3) AS avg_percent_rank,
       ROUND((PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY pr))::NUMERIC, 3) AS median_percent_rank
FROM p
GROUP BY attrition_flag;

-- A8. Two-signal segments with a CTE: low activity (<= 55 transactions) x Q4/Q1 drop (< 0.5).
WITH s AS (
    SELECT CASE WHEN total_trans_ct <= 55 THEN 'low activity' ELSE 'normal activity' END AS activity,
           CASE WHEN total_ct_chng_q4_q1 < 0.5 THEN 'big drop' ELSE 'no big drop' END     AS q4_vs_q1,
           attrition_flag
    FROM customers
)
SELECT activity, q4_vs_q1, COUNT(*) AS customers,
       ROUND(100.0 * COUNT(*) FILTER (WHERE attrition_flag = 'Churned') / COUNT(*), 1) AS churn_rate_pct
FROM s
GROUP BY activity, q4_vs_q1
ORDER BY churn_rate_pct DESC;
