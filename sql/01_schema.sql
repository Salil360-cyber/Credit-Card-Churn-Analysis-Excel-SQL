-- 01_schema.sql : tables for the credit card churn project (PostgreSQL 14+)
-- stg_cleaned holds data/cleaned_data.csv exactly as written by scripts/clean_data.py (including the Python-made
-- derived columns). customers keeps only the customer facts. All derived columns are rebuilt in SQL (file 06) and
-- compared with the Python ones in file 07, so the two implementations check each other.

DROP VIEW  IF EXISTS v_retention_targets, v_risk_scorecard, v_customer_features CASCADE;
DROP TABLE IF EXISTS risk_params, customers, stg_cleaned CASCADE;

CREATE TABLE stg_cleaned (
    clientnum                 BIGINT,
    attrition_flag            TEXT,
    customer_age              INT,
    gender                    TEXT,
    dependent_count           INT,
    education_level           TEXT,
    marital_status            TEXT,
    income_category           TEXT,
    card_category             TEXT,
    months_on_book            INT,
    total_relationship_count  INT,
    months_inactive_12_mon    INT,
    contacts_count_12_mon     INT,
    credit_limit              NUMERIC(10,1),
    total_revolving_bal       INT,
    avg_open_to_buy           NUMERIC(10,1),
    total_amt_chng_q4_q1      NUMERIC(6,3),
    total_trans_amt           INT,
    total_trans_ct            INT,
    total_ct_chng_q4_q1       NUMERIC(6,3),
    avg_utilization_ratio     NUMERIC(6,3),
    age_group                 TEXT,
    spend_tier                TEXT,
    risk_score                INT,
    risk_tier                 TEXT,
    dataset_split             TEXT
);

CREATE TABLE customers (
    clientnum                 BIGINT PRIMARY KEY,
    attrition_flag            TEXT    NOT NULL CHECK (attrition_flag IN ('Active', 'Churned')),
    customer_age              INT     NOT NULL CHECK (customer_age BETWEEN 18 AND 100),
    gender                    TEXT    NOT NULL CHECK (gender IN ('F', 'M')),
    dependent_count           INT     NOT NULL CHECK (dependent_count >= 0),
    education_level           TEXT    NOT NULL,
    marital_status            TEXT    NOT NULL,
    income_category           TEXT    NOT NULL,
    card_category             TEXT    NOT NULL CHECK (card_category IN ('Blue', 'Silver', 'Gold', 'Platinum')),
    months_on_book            INT     NOT NULL,
    total_relationship_count  INT     NOT NULL,
    months_inactive_12_mon    INT     NOT NULL CHECK (months_inactive_12_mon BETWEEN 0 AND 12),
    contacts_count_12_mon     INT     NOT NULL CHECK (contacts_count_12_mon >= 0),
    credit_limit              NUMERIC(10,1) NOT NULL CHECK (credit_limit > 0),
    total_revolving_bal       INT     NOT NULL CHECK (total_revolving_bal >= 0),
    avg_open_to_buy           NUMERIC(10,1) NOT NULL,
    total_amt_chng_q4_q1      NUMERIC(6,3)  NOT NULL,
    total_trans_amt           INT     NOT NULL CHECK (total_trans_amt >= 0),
    total_trans_ct            INT     NOT NULL CHECK (total_trans_ct >= 0),
    total_ct_chng_q4_q1       NUMERIC(6,3)  NOT NULL,
    avg_utilization_ratio     NUMERIC(6,3)  NOT NULL CHECK (avg_utilization_ratio BETWEEN 0 AND 1),
    dataset_split             TEXT    NOT NULL CHECK (dataset_split IN ('Train', 'Test'))
);
