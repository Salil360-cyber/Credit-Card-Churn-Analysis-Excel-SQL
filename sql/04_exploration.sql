-- 04_exploration.sql : 15 business questions answered with SELECT, GROUP BY, CASE, HAVING, FILTER and subqueries.

-- Q1. How many customers churned, and what is the overall churn rate?
SELECT COUNT(*)                                                              AS customers,
       COUNT(*) FILTER (WHERE attrition_flag = 'Churned')                    AS churned,
       ROUND(100.0 * COUNT(*) FILTER (WHERE attrition_flag = 'Churned') / COUNT(*), 2) AS churn_rate_pct
FROM customers;

-- Q2. Churn rate by card category. (Blue is the biggest group, but is it the highest-churn group?)
SELECT card_category,
       COUNT(*)                                                                         AS customers,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1)                               AS pct_of_customers,
       COUNT(*) FILTER (WHERE attrition_flag = 'Churned')                               AS churned,
       ROUND(100.0 * COUNT(*) FILTER (WHERE attrition_flag = 'Churned') / COUNT(*), 1)  AS churn_rate_pct
FROM customers
GROUP BY card_category
ORDER BY churn_rate_pct DESC;

-- Q3. Churn rate by income category (Unknown kept as its own group).
SELECT income_category,
       COUNT(*)                                                                         AS customers,
       ROUND(100.0 * COUNT(*) FILTER (WHERE attrition_flag = 'Churned') / COUNT(*), 1)  AS churn_rate_pct
FROM customers
GROUP BY income_category
ORDER BY CASE income_category WHEN 'Less than $40K' THEN 1 WHEN '$40K - $60K' THEN 2 WHEN '$60K - $80K' THEN 3
                              WHEN '$80K - $120K' THEN 4 WHEN '$120K +' THEN 5 ELSE 6 END;

-- Q4. Churn rate by age group.
SELECT CASE WHEN customer_age < 35 THEN 'Under 35' WHEN customer_age < 45 THEN '35-44' WHEN customer_age < 55 THEN '45-54'
            WHEN customer_age < 65 THEN '55-64' ELSE '65+' END                          AS age_group,
       COUNT(*)                                                                         AS customers,
       ROUND(100.0 * COUNT(*) FILTER (WHERE attrition_flag = 'Churned') / COUNT(*), 1)  AS churn_rate_pct,
       ROUND(AVG(total_trans_amt), 0)                                                   AS avg_annual_spend
FROM customers
GROUP BY 1
ORDER BY MIN(customer_age);

-- Q5. Churn rate by gender and education (HAVING keeps only groups of at least 400 customers so rates are stable).
SELECT gender, education_level, COUNT(*) AS customers,
       ROUND(100.0 * COUNT(*) FILTER (WHERE attrition_flag = 'Churned') / COUNT(*), 1) AS churn_rate_pct
FROM customers
GROUP BY gender, education_level
HAVING COUNT(*) >= 400
ORDER BY churn_rate_pct DESC;

-- Q6. Churn rate by number of transactions in 12 months.
SELECT CASE WHEN total_trans_ct <= 30 THEN '10-30' WHEN total_trans_ct <= 40 THEN '31-40' WHEN total_trans_ct <= 50 THEN '41-50'
            WHEN total_trans_ct <= 60 THEN '51-60' WHEN total_trans_ct <= 70 THEN '61-70' WHEN total_trans_ct <= 80 THEN '71-80'
            WHEN total_trans_ct <= 100 THEN '81-100' ELSE '101+' END                    AS transaction_band,
       COUNT(*)                                                                         AS customers,
       COUNT(*) FILTER (WHERE attrition_flag = 'Churned')                               AS churned,
       ROUND(100.0 * COUNT(*) FILTER (WHERE attrition_flag = 'Churned') / COUNT(*), 1)  AS churn_rate_pct
FROM customers
GROUP BY 1
ORDER BY MIN(total_trans_ct);

-- Q7. Churn rate by change in transaction count from Q1 to Q4 (1.0 = no change).
SELECT CASE WHEN total_ct_chng_q4_q1 < 0.4 THEN 'a) below 0.4' WHEN total_ct_chng_q4_q1 < 0.5 THEN 'b) 0.4-0.5'
            WHEN total_ct_chng_q4_q1 < 0.6 THEN 'c) 0.5-0.6' WHEN total_ct_chng_q4_q1 < 0.7 THEN 'd) 0.6-0.7'
            WHEN total_ct_chng_q4_q1 < 0.8 THEN 'e) 0.7-0.8' WHEN total_ct_chng_q4_q1 < 1.0 THEN 'f) 0.8-1.0'
            ELSE 'g) 1.0 and above' END                                                 AS q4_vs_q1_change,
       COUNT(*)                                                                         AS customers,
       ROUND(100.0 * COUNT(*) FILTER (WHERE attrition_flag = 'Churned') / COUNT(*), 1)  AS churn_rate_pct
FROM customers
GROUP BY 1
ORDER BY 1;

-- Q8. Churn rate by contacts with the bank, products held and inactive months (three small tables in one result).
SELECT 'contacts' AS signal, contacts_count_12_mon AS value, COUNT(*) AS customers,
       ROUND(100.0 * COUNT(*) FILTER (WHERE attrition_flag = 'Churned') / COUNT(*), 1) AS churn_rate_pct
FROM customers GROUP BY contacts_count_12_mon
UNION ALL
SELECT 'products', total_relationship_count, COUNT(*),
       ROUND(100.0 * COUNT(*) FILTER (WHERE attrition_flag = 'Churned') / COUNT(*), 1)
FROM customers GROUP BY total_relationship_count
UNION ALL
SELECT 'inactive_months', months_inactive_12_mon, COUNT(*),
       ROUND(100.0 * COUNT(*) FILTER (WHERE attrition_flag = 'Churned') / COUNT(*), 1)
FROM customers GROUP BY months_inactive_12_mon
ORDER BY signal, value;

-- Q9. Customers with no revolving balance vs the rest.
SELECT CASE WHEN total_revolving_bal = 0 THEN 'Zero balance' ELSE 'Has balance' END AS balance_group,
       COUNT(*)                                                                      AS customers,
       ROUND(100.0 * COUNT(*) FILTER (WHERE attrition_flag = 'Churned') / COUNT(*), 1) AS churn_rate_pct
FROM customers
GROUP BY 1;

-- Q10. Active vs churned customers side by side (averages per group).
SELECT attrition_flag,
       COUNT(*)                          AS customers,
       ROUND(AVG(total_trans_amt), 0)    AS avg_annual_spend,
       ROUND(AVG(total_trans_ct), 1)     AS avg_transactions,
       ROUND(AVG(total_ct_chng_q4_q1), 2) AS avg_q4_vs_q1_change,
       ROUND(AVG(contacts_count_12_mon), 2) AS avg_contacts,
       ROUND(AVG(total_relationship_count), 2) AS avg_products,
       ROUND(AVG(avg_utilization_ratio), 3) AS avg_utilization,
       ROUND(AVG(credit_limit), 0)       AS avg_credit_limit
FROM customers
GROUP BY attrition_flag
ORDER BY attrition_flag;

-- Q11. Spend tier vs churn (tiers: Low < 2,500, Medium < 5,000, High < 10,000, Premium).
SELECT CASE WHEN total_trans_amt < 2500 THEN '1 Low' WHEN total_trans_amt < 5000 THEN '2 Medium'
            WHEN total_trans_amt < 10000 THEN '3 High' ELSE '4 Premium' END            AS spend_tier,
       COUNT(*)                                                                         AS customers,
       ROUND(100.0 * COUNT(*) FILTER (WHERE attrition_flag = 'Churned') / COUNT(*), 1)  AS churn_rate_pct
FROM customers
GROUP BY 1
ORDER BY 1;

-- Q12. Lost high-value customers: churned customers who spent more than the average Active customer (subquery).
SELECT COUNT(*)                         AS churned_above_avg_active_spend,
       SUM(total_trans_amt)             AS their_annual_spend
FROM customers
WHERE attrition_flag = 'Churned'
  AND total_trans_amt > (SELECT AVG(total_trans_amt) FROM customers WHERE attrition_flag = 'Active');

-- Q13. Top 10 Active customers by 12-month spend.
SELECT clientnum, card_category, income_category, total_trans_amt, total_trans_ct, total_revolving_bal
FROM customers
WHERE attrition_flag = 'Active'
ORDER BY total_trans_amt DESC, clientnum
LIMIT 10;

-- Q14. Card category x income: where is churn concentrated? (groups of 100+ customers only)
SELECT card_category, income_category, COUNT(*) AS customers,
       ROUND(100.0 * COUNT(*) FILTER (WHERE attrition_flag = 'Churned') / COUNT(*), 1) AS churn_rate_pct
FROM customers
GROUP BY card_category, income_category
HAVING COUNT(*) >= 100
ORDER BY churn_rate_pct DESC
LIMIT 8;

-- Q15. What share of all churners sit in customers with 55 or fewer transactions?
SELECT ROUND(100.0 * COUNT(*) FILTER (WHERE total_trans_ct <= 55) / COUNT(*), 1) AS pct_of_all_customers,
       ROUND(100.0 * COUNT(*) FILTER (WHERE total_trans_ct <= 55 AND attrition_flag = 'Churned')
             / COUNT(*) FILTER (WHERE attrition_flag = 'Churned'), 1)           AS pct_of_all_churners
FROM customers;
