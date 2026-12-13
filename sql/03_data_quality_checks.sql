-- 03_data_quality_checks.sql : every check returns PASS or FAIL. All 10 should PASS before any analysis.
WITH checks AS (
    SELECT 1 AS n, 'Row count is 10,127' AS check_name,
           CASE WHEN COUNT(*) = 10127 THEN 'PASS' ELSE 'FAIL' END AS result, COUNT(*)::TEXT AS found
    FROM customers
  UNION ALL
    SELECT 2, 'No duplicate clientnum',
           CASE WHEN COUNT(*) = COUNT(DISTINCT clientnum) THEN 'PASS' ELSE 'FAIL' END, (COUNT(*) - COUNT(DISTINCT clientnum))::TEXT
    FROM customers
  UNION ALL
    SELECT 3, 'Churned customers = 1,627 (16.07%)',
           CASE WHEN COUNT(*) FILTER (WHERE attrition_flag = 'Churned') = 1627 THEN 'PASS' ELSE 'FAIL' END,
           COUNT(*) FILTER (WHERE attrition_flag = 'Churned')::TEXT
    FROM customers
  UNION ALL
    SELECT 4, 'Open-to-buy = credit limit - revolving balance',
           CASE WHEN COUNT(*) FILTER (WHERE ABS(credit_limit - total_revolving_bal - avg_open_to_buy) > 0.5) = 0 THEN 'PASS' ELSE 'FAIL' END,
           COUNT(*) FILTER (WHERE ABS(credit_limit - total_revolving_bal - avg_open_to_buy) > 0.5)::TEXT
    FROM customers
  UNION ALL
    SELECT 5, 'Utilization = revolving balance / credit limit',
           CASE WHEN COUNT(*) FILTER (WHERE ABS(total_revolving_bal / credit_limit - avg_utilization_ratio) > 0.001) = 0 THEN 'PASS' ELSE 'FAIL' END,
           COUNT(*) FILTER (WHERE ABS(total_revolving_bal / credit_limit - avg_utilization_ratio) > 0.001)::TEXT
    FROM customers
  UNION ALL
    SELECT 6, 'Transaction amount > 0 whenever transaction count > 0',
           CASE WHEN COUNT(*) FILTER (WHERE total_trans_ct > 0 AND total_trans_amt = 0) = 0 THEN 'PASS' ELSE 'FAIL' END,
           COUNT(*) FILTER (WHERE total_trans_ct > 0 AND total_trans_amt = 0)::TEXT
    FROM customers
  UNION ALL
    SELECT 7, 'Average spend per transaction between 5 and 500',
           CASE WHEN COUNT(*) FILTER (WHERE total_trans_amt::NUMERIC / NULLIF(total_trans_ct, 0) NOT BETWEEN 5 AND 500) = 0 THEN 'PASS' ELSE 'FAIL' END,
           COUNT(*) FILTER (WHERE total_trans_amt::NUMERIC / NULLIF(total_trans_ct, 0) NOT BETWEEN 5 AND 500)::TEXT
    FROM customers
  UNION ALL
    SELECT 8, 'Train / Test split is about 70 / 30',
           CASE WHEN ABS(AVG((dataset_split = 'Train')::INT) - 0.70) < 0.02 THEN 'PASS' ELSE 'FAIL' END,
           ROUND(AVG((dataset_split = 'Train')::INT) * 100, 1)::TEXT || '% train'
    FROM customers
  UNION ALL
    SELECT 9, 'customers matches stg_cleaned (same ids)',
           CASE WHEN (SELECT COUNT(*) FROM stg_cleaned s FULL JOIN customers c USING (clientnum) WHERE s.clientnum IS NULL OR c.clientnum IS NULL) = 0 THEN 'PASS' ELSE 'FAIL' END,
           (SELECT COUNT(*) FROM stg_cleaned s FULL JOIN customers c USING (clientnum) WHERE s.clientnum IS NULL OR c.clientnum IS NULL)::TEXT
  UNION ALL
    SELECT 10, 'Unknown is used for missing income / education / marital status (not NULL)',
           CASE WHEN COUNT(*) FILTER (WHERE income_category IS NULL OR education_level IS NULL OR marital_status IS NULL) = 0 THEN 'PASS' ELSE 'FAIL' END,
           COUNT(*) FILTER (WHERE income_category = 'Unknown')::TEXT || ' unknown incomes'
    FROM customers
)
SELECT n, check_name, result, found FROM checks ORDER BY n;
