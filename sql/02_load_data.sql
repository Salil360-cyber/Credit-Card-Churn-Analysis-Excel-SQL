-- 02_load_data.sql : loads data/cleaned_data.csv. Run from the repository root with psql (see README).
-- In pgAdmin: right-click stg_cleaned -> Import/Export Data -> choose data/cleaned_data.csv, Header = on, then run the INSERT below.
\copy stg_cleaned FROM 'data/cleaned_data.csv' WITH (FORMAT csv, HEADER true)

INSERT INTO customers
SELECT clientnum, attrition_flag, customer_age, gender, dependent_count, education_level, marital_status,
       income_category, card_category, months_on_book, total_relationship_count, months_inactive_12_mon,
       contacts_count_12_mon, credit_limit, total_revolving_bal, avg_open_to_buy, total_amt_chng_q4_q1,
       total_trans_amt, total_trans_ct, total_ct_chng_q4_q1, avg_utilization_ratio, dataset_split
FROM stg_cleaned;

SELECT 'stg_cleaned' AS table_name, COUNT(*) AS rows_loaded FROM stg_cleaned
UNION ALL SELECT 'customers', COUNT(*) FROM customers;
