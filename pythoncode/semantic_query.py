import re
import psycopg2
from qdrant_client import QdrantClient
from qdrant_client.http.models import Filter, FieldCondition, MatchValue
from sentence_transformers import SentenceTransformer

# -------------------------------
# CONFIG
# -------------------------------
POSTGRES_CONFIG = {
    "host": "postgres",
    "dbname": "policydb",
    "user": "policyuser",
    "password": "policypass",
    "port": 5432,
}

QDRANT_URL = "http://qdrant:6333"
COLLECTION_NAME = "policy_chunks"
TOP_K = 5

# -------------------------------
print("🔍 PRIVACY POLICY DISCOVERY")

# -------------------------------
# Load embedding model
# -------------------------------
model = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")

# -------------------------------
# DB Helpers
# -------------------------------
def get_postgres_connection():
    return psycopg2.connect(**POSTGRES_CONFIG)


def fetch_known_domains():
    conn = get_postgres_connection()
    cur = conn.cursor()
    cur.execute("SELECT domain FROM policy_scopes")
    domains = [row[0].lower() for row in cur.fetchall()]
    cur.close()
    conn.close()
    return domains


def fetch_policy_scopes(domain):
    conn = get_postgres_connection()
    cur = conn.cursor()

    cur.execute(
        "SELECT * FROM policy_scopes WHERE domain = %s",
        (domain,)
    )

    row = cur.fetchone()
    colnames = [desc[0] for desc in cur.description]

    cur.close()
    conn.close()

    if not row:
        return None

    return dict(zip(colnames, row))


# -------------------------------
# Smart Domain Detection
# -------------------------------
def extract_domain_smart(query: str, known_domains: list[str]):
    query = query.lower()

    # 1️⃣ Exact domain match
    for domain in known_domains:
        if domain in query:
            return domain

    # 2️⃣ Base name match (againstdata → againstdata.com)
    words = re.findall(r'\b[a-zA-Z0-9-]+\b', query)

    for word in words:
        for domain in known_domains:
            base = domain.split('.')[0]
            if word == base:
                return domain

    return None


# -------------------------------
# Qdrant Client
# -------------------------------
qdrant = QdrantClient(url=QDRANT_URL)

# -------------------------------
# USER INPUT
# -------------------------------
query = input("Ask your privacy question: ").strip()

known_domains = fetch_known_domains()
domain = extract_domain_smart(query, known_domains)

if not domain:
    print("❌ No domain detected in question.")
    exit(0)

print(f"📌 Domain detected: {domain}")

# -------------------------------
# Fetch policy scopes (FACTS)
# -------------------------------
scopes = fetch_policy_scopes(domain)

if scopes:
    print("\n📊 POLICY SCOPES (FACTS):")
    for key, value in scopes.items():
        if key not in ("id", "domain", "created_at", "updated_at"):
            print(f"  - {key}: {value}")

# -------------------------------
# Semantic Search (EVIDENCE)
# -------------------------------
query_vector = model.encode(query).tolist()

search_filter = Filter(
    must=[
        FieldCondition(
            key="domain",
            match=MatchValue(value=domain)
        )
    ]
)

results = qdrant.search(
    collection_name=COLLECTION_NAME,
    query_vector=query_vector,
    limit=TOP_K,
    query_filter=search_filter
)

# -------------------------------
# Display Results
# -------------------------------
print("\n🧠 POLICY TEXT CONTEXT:\n")

if not results:
    print("❌ No relevant policy text found.")
else:
    for i, hit in enumerate(results, start=1):
        payload = hit.payload or {}
        print(f"{i}. Score: {hit.score:.4f}")
        print(payload.get("text", "")[:700])
        print("-" * 80)
