import pandas as pd
import psycopg2

print("INSERT POLICY SCOPES STARTED")

# Load the mapper output CSV (from previous step)
# You can also integrate mapper directly here later
df = pd.read_csv("../policy_urls.csv")

# Example scope mapping logic (expandable to all 32 scopes)
def map_scopes(policy_text):
    text = policy_text.lower()
    return {
        "registration_user_control_and_account_management": "account" in text or "registration" in text,
        "service_provision": "service" in text,
        "customization_and_personalization": "customize" in text or "personalization" in text,
        "business_operations": "business" in text or "operations" in text,
        "legal_and_security_purposes": "legal" in text or "security" in text,
        "customer_service_customer_feedback_and_support": "support" in text or "feedback" in text,
        "advertising_and_marketing_not_requiring_user_consent": "advertising" in text or "marketing" in text,
        "statistical_and_anonymized_uses_public_and_research_benefits": "research" in text or "statistical" in text,
        "diagnostics_service_maintenance_and_quality_improvement_crash_r": "diagnostic" in text or "maintenance" in text,
        "analytics_research_and_measurement": "analytics" in text,
        "international_data_transfers_within_the_same_company_group": "international" in text or "transfer" in text,
        "development_of_ai_and_biometric_features": "ai" in text or "biometric" in text,
        "developing_new_services": "new service" in text or "develop" in text,
        "security_and_fraud_prevention": "fraud" in text,
        "user_communication": "email" in text or "communication" in text,
        "profiling_and_automated_decision_making": "profiling" in text or "automated" in text,
        "emergency_and_public_interest_uses": "emergency" in text or "public interest" in text,
        "third_party_data_sharing_and_services": "third party" in text or "partners" in text,
        "mergers_and_acquisitions": "merger" in text or "acquisition" in text,
        "data_enrichment": "enrichment" in text,
        "use_of_cookies_and_tracking_technologies": "cookie" in text or "tracking" in text,
        "publicity_and_social_media_social_media_integrations": "social media" in text or "publicity" in text,
        "rights_management": "rights" in text,
        "data_collection_from_devices": "device" in text,
        "participation_in_promotions": "promotion" in text,
        "sensitive_personal_data_processing": "sensitive" in text,
        "public_content_sharing": "public content" in text,
        "email_marketing": "email marketing" in text,
        "biometric_data_stored_locally": "biometric" in text,
        "training_ai_algorithms_and_models": "training" in text or "ai" in text,
        "cross_context_behavioral_advertising": "behavioral advertising" in text,
        "childrens_personal_information": "children" in text,
    }

# Connect to PostgreSQL container using Docker Compose credentials
conn = psycopg2.connect(
    host="localhost",
    port=5432,
    database="policydb",
    user="policyuser",
    password="policypass"
)
cur = conn.cursor()

for idx, row in df.iterrows():
    domain = row["domain"]

    # TEMP: Simulated policy text
    # Later replace this with scraping or real policy content
    policy_text = """
    We provide services and improve security.
    We may use cookies and analytics.
    We do not knowingly collect children data.
    """

    scopes = map_scopes(policy_text)

    # Build dynamic column & value lists
    columns = ", ".join(["id", "domain"] + list(scopes.keys()))
    placeholders = ", ".join(["%s"] * (2 + len(scopes)))
    values = [idx + 1, domain] + list(scopes.values())

    # SQL query
    sql = f"""
        INSERT INTO policy_scopes ({columns})
        VALUES ({placeholders})
        ON CONFLICT (id) DO NOTHING
    """
    cur.execute(sql, values)

conn.commit()
cur.close()
conn.close()

print("INSERT COMPLETED")
