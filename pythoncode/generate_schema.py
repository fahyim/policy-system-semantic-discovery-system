print("SCRIPT STARTED")

import pandas as pd
import psycopg2
import re

# ---------- CONFIG ----------
EXCEL_FILE = "Template 1.xlsx"
TABLE_NAME = "policy_scopes"

DB_CONFIG = {
    "host": "postgres",
    "dbname": "policydb",
    "user": "policyuser",
    "password": "policypass"
}
# ----------------------------

def normalize_column(name: str) -> str:
    name = name.lower()
    name = re.sub(r'[^a-z0-9]+', '_', name)
    return name.strip('_')

# 1️⃣ Read Excel
df = pd.read_excel(EXCEL_FILE)

# Change this if your column name is different
scopes = df["SCOPES"].dropna().unique()

# 2️⃣ Build dynamic column definitions
columns_sql = []
for scope in scopes:
    col_name = normalize_column(scope)
    columns_sql.append(f"    {col_name} BOOLEAN")

columns_sql_str = ",\n".join(columns_sql)

# 3️⃣ Final CREATE TABLE SQL
create_table_sql = f"""
CREATE TABLE IF NOT EXISTS {TABLE_NAME} (
    id INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    domain TEXT,
{columns_sql_str},
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);
"""

print(create_table_sql)

# 4️⃣ Execute in PostgreSQL
conn = psycopg2.connect(**DB_CONFIG)
cur = conn.cursor()
cur.execute(create_table_sql)
conn.commit()
cur.close()
conn.close()

print("✅ TABLE CREATED / VERIFIED SUCCESSFULLY")
