import pandas as pd
import psycopg2
from collections import defaultdict
from datetime import datetime, UTC

print("POLICY SCOPE MAPPER (REAL DATA) STARTED")

# -------------------------
# CONFIG
# -------------------------
CSV_PATH = "policy_chunks.csv"

DB_CONFIG = {
    "host": "policy_postgres",
    "port": 5432,
    "dbname": "policydb",
    "user": "policyuser",
    "password": "policypass"
}

TEXT_COLUMN = "text"

# -------------------------
# SCOPE → KEYWORDS (MATCHES TABLE)
# -------------------------
SCOPE_KEYWORDS = {
    "registration_user_control_and_account_management": [
        "register", "account", "login", "sign up", "user control"
    ],
    "service_provision": [
        "provide service", "service", "features", "platform", "app"
    ],
    "customization_and_personalization": [
        "personalize", "customization", "preferences"
    ],
    "business_operations": [
        "business operations", "internal operations"
    ],
    "legal_and_security_purposes": [
        "legal", "law", "security", "fraud", "compliance"
    ],
    "customer_service_customer_feedback_and_support": [
        "customer support", "feedback", "help", "support"
    ],
    "advertising_and_marketing_not_requiring_user_consent": [
        "advertising", "marketing", "promotion"
    ],
    "statistical_and_anonymized_uses_public_and_research_benefits": [
        "anonymized", "statistics", "research"
    ],
    "diagnostics_service_maintenance_and_quality_improvement_crash_r": [
        "diagnostics", "crash", "quality improvement", "maintenance"
    ],
    "analytics_research_and_measurement": [
        "analytics", "measure", "research", "improve our services"
    ],
    "international_data_transfers_within_the_same_company_group": [
        "international transfer", "cross-border", "global"
    ],
    "development_of_ai_and_biometric_features": [
        "ai", "artificial intelligence", "biometric"
    ],
    "developing_new_services": [
        "new services", "develop new"
    ],
    "security_and_fraud_prevention": [
        "fraud prevention", "security monitoring"
    ],
    "user_communication": [
        "email", "notification", "communication", "contact you"
    ],
    "profiling_and_automated_decision_making": [
        "profiling", "automated decision"
    ],
    "emergency_and_public_interest_uses": [
        "emergency", "public interest"
    ],
    "third_party_data_sharing_and_services": [
        "third party", "partners", "vendors", "service provider"
    ],
    "mergers_and_acquisitions": [
        "merger", "acquisition"
    ],
    "data_enrichment": [
        "data enrichment", "enhance data"
    ],
    "use_of_cookies_and_tracking_technologies": [
        "cookie", "tracking", "analytics"
    ],
    "publicity_and_social_media_social_media_integrations": [
        "social media", "publicity"
    ],
    "rights_management": [
        "access", "delete", "data rights"
    ],
    "data_collection_from_devices": [
        "device", "sensor", "device data"
    ],
    "participation_in_promotions": [
        "promotion", "contest", "giveaway"
    ],
    "sensitive_personal_data_processing": [
        "sensitive personal data"
    ],
    "public_content_sharing": [
        "public content", "share publicly"
    ],
    "email_marketing": [
        "email marketing", "marketing email"
    ],
    "biometric_data_stored_locally": [
        "biometric stored locally"
    ],
    "training_ai_algorithms_and_models": [
        "train ai", "machine learning model"
    ],
    "cross_context_behavioral_advertising": [
        "behavioral advertising"
    ],
    "children_s_personal_information": [
        "children", "child", "under 13", "minor"
    ]
}

# -------------------------
# LOAD POLICY CHUNKS
# -------------------------
df = pd.read_csv(CSV_PATH)
if not {"domain", TEXT_COLUMN}.issubset(df.columns):
    raise ValueError("CSV must contain 'domain' and 'text' columns")

df[TEXT_COLUMN] = df[TEXT_COLUMN].astype(str).str.lower()
print(f"Loaded {len(df)} policy chunks")

# -------------------------
# AGGREGATE SCOPES PER DOMAIN
# -------------------------
domain_scope_map = defaultdict(lambda: {k: False for k in SCOPE_KEYWORDS})

for _, row in df.iterrows():
    domain = row["domain"]
    text = row[TEXT_COLUMN]

    for scope, keywords in SCOPE_KEYWORDS.items():
        if any(keyword in text for keyword in keywords):
            domain_scope_map[domain][scope] = True

print(f"Total domains to process: {len(domain_scope_map)}")

# -------------------------
# DATABASE CONNECTION
# -------------------------
conn = psycopg2.connect(**DB_CONFIG)
cursor = conn.cursor()

# -------------------------
# DELETE + INSERT (NO ID PROVIDED)
# -------------------------
DELETE_SQL = "DELETE FROM policy_scopes WHERE domain = %s;"

INSERT_SQL = f"""
INSERT INTO policy_scopes (
    domain,
    {",".join(SCOPE_KEYWORDS.keys())},
    updated_at
)
VALUES (
    %s,
    {",".join(["%s"] * len(SCOPE_KEYWORDS))},
    %s
);
"""

# -------------------------
# WRITE DATA
# -------------------------
for domain, scopes in domain_scope_map.items():
    # Delete existing row
    cursor.execute(DELETE_SQL, (domain,))

    # Insert fresh row
    values = [domain] + [scopes[col] for col in SCOPE_KEYWORDS.keys()] + [datetime.now(UTC)]
    cursor.execute(INSERT_SQL, values)

conn.commit()
cursor.close()
conn.close()

print("POLICY SCOPES UPDATED IN POSTGRES ✅")
