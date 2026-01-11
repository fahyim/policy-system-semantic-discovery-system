import re
import sys
import psycopg2
import requests
from qdrant_client import QdrantClient
from qdrant_client.http.models import Filter, FieldCondition, MatchValue
from sentence_transformers import SentenceTransformer

# --------------------------------
# CONFIG
# --------------------------------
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

OLLAMA_URL = "http://ollama:11434/api/generate"
OLLAMA_MODEL = "tinyllama:latest"

# --------------------------------
print("🤖 PRIVACY POLICY AI ASSISTANT")

# --------------------------------
# Models & Clients
# --------------------------------
embedder = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")
qdrant = QdrantClient(url=QDRANT_URL)

# --------------------------------
# DB Helpers
# --------------------------------
def get_pg_conn():
    return psycopg2.connect(**POSTGRES_CONFIG)


def fetch_known_domains():
    conn = get_pg_conn()
    cur = conn.cursor()
    cur.execute("SELECT domain FROM policy_scopes")
    domains = [r[0].lower() for r in cur.fetchall()]
    cur.close()
    conn.close()
    return domains


def fetch_policy_scopes(domain):
    conn = get_pg_conn()
    cur = conn.cursor()
    cur.execute("SELECT * FROM policy_scopes WHERE domain = %s", (domain,))
    row = cur.fetchone()
    cols = [d[0] for d in cur.description]
    cur.close()
    conn.close()

    if not row:
        return None

    return dict(zip(cols, row))


# --------------------------------
# Smart Domain Detection
# --------------------------------
def extract_domain(query, known_domains):
    q = query.lower()

    for d in known_domains:
        if d in q:
            return d

    words = re.findall(r'\b[a-z0-9-]+\b', q)
    for word in words:
        for d in known_domains:
            if word == d.split(".")[0]:
                return d

    return None


# --------------------------------
# Semantic Search with Sources
# --------------------------------
def fetch_policy_chunks(query, domain):
    vector = embedder.encode(query).tolist()

    search_filter = Filter(
        must=[FieldCondition(key="domain", match=MatchValue(value=domain))]
    )

    results = qdrant.search(
        collection_name=COLLECTION_NAME,
        query_vector=vector,
        limit=TOP_K,
        query_filter=search_filter,
    )

    # Return both text and url
    return [{"text": r.payload.get("text", ""), "url": r.payload.get("url", domain)} for r in results]


# --------------------------------
# Ollama Answer Generator
# --------------------------------
def generate_answer(question, domain, scopes, chunks):
    # Only include scopes that are True
    scope_facts = "\n".join(
        f"- {k}: {v}"
        for k, v in scopes.items()
        if k not in ("id", "domain", "created_at", "updated_at") and v
    )

    context = "\n\n".join([c["text"] for c in chunks])

    prompt = f"""
You are a privacy compliance assistant.

Answer ONLY using the information provided below.
If the answer is not present, say "The policy does not explicitly state this."

DOMAIN:
{domain}

POLICY FACTS (BOOLEAN SCOPES):
{scope_facts}

POLICY TEXT EXCERPTS:
{context}

QUESTION:
{question}

ANSWER:
"""

    try:
        response = requests.post(
            OLLAMA_URL,
            json={
                "model": OLLAMA_MODEL,
                "prompt": prompt,
                "stream": False,
                "temperature": 0.2
            },
            timeout=120,
        )

        response.raise_for_status()
        data = response.json()
        if "response" in data:
            return data["response"].strip()
        elif "text" in data:
            return data["text"].strip()
        else:
            return "❌ Ollama returned no answer."

    except requests.exceptions.RequestException as e:
        return f"❌ Ollama request failed: {e}"


# --------------------------------
# MAIN
# --------------------------------
if len(sys.argv) > 1:
    question = " ".join(sys.argv[1:])
else:
    question = input("Ask your privacy question: ").strip()

domains = fetch_known_domains()
domain = extract_domain(question, domains)

if not domain:
    print("❌ Could not detect domain from question.")
    exit(0)

print(f"📌 Domain detected: {domain}")

scopes = fetch_policy_scopes(domain)
if not scopes:
    print("❌ No policy scope data found.")
    exit(0)

chunks = fetch_policy_chunks(question, domain)
if not chunks:
    print("❌ No policy text found.")
    exit(0)

answer = generate_answer(question, domain, scopes, chunks)

print("\n✅ FINAL ANSWER:\n")
print(answer)

# --------------------------------
# Display sources & scopes used
# --------------------------------
print("\n📌 SOURCES & SCOPES USED:\n")
seen_urls = set()
used_scopes = [k for k, v in scopes.items() if k not in ("id", "domain", "created_at", "updated_at") and v]

for i, c in enumerate(chunks, 1):
    url = c['url']
    if url in seen_urls:
        continue
    seen_urls.add(url)
    print(f"{i}. URL: {url}\n   Scope(s): {', '.join(used_scopes)}\n")
