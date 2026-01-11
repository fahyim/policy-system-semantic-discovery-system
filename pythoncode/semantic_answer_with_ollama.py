import re
import sys
import psycopg2
import requests
from typing import List, Dict, Optional, Any

from qdrant_client import QdrantClient
from qdrant_client.http.models import Filter, FieldCondition, MatchValue

from sentence_transformers import SentenceTransformer

# ────────────────────────────────────────────────────────────────
# CONFIGURATION
# ────────────────────────────────────────────────────────────────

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

# Global lazy-loaded objects
_embedder: Optional[SentenceTransformer] = None
_qdrant: Optional[QdrantClient] = None


def get_embedder() -> SentenceTransformer:
    global _embedder
    if _embedder is None:
        print("Loading sentence-transformers model... (first time may be slow)")
        _embedder = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")
    return _embedder


def get_qdrant() -> QdrantClient:
    global _qdrant
    if _qdrant is None:
        _qdrant = QdrantClient(url=QDRANT_URL)
    return _qdrant


# ────────────────────────────────────────────────────────────────
# DATABASE HELPERS
# ────────────────────────────────────────────────────────────────

def get_pg_conn():
    return psycopg2.connect(**POSTGRES_CONFIG)


def fetch_known_domains() -> List[str]:
    """Fetch all known domains from policy_scopes table"""
    conn = get_pg_conn()
    cur = conn.cursor()
    cur.execute("SELECT domain FROM policy_scopes")
    domains = [r[0].lower() for r in cur.fetchall()]
    cur.close()
    conn.close()
    return domains


def fetch_policy_scopes(domain: str) -> Optional[Dict[str, Any]]:
    """Fetch policy scope row for given domain"""
    conn = get_pg_conn()
    cur = conn.cursor()
    cur.execute("SELECT * FROM policy_scopes WHERE domain = %s", (domain,))
    row = cur.fetchone()
    if row is None:
        cur.close()
        conn.close()
        return None

    columns = [desc[0] for desc in cur.description]
    result = dict(zip(columns, row))

    cur.close()
    conn.close()
    return result


# ────────────────────────────────────────────────────────────────
# DOMAIN EXTRACTION
# ────────────────────────────────────────────────────────────────

def extract_domain(query: str, known_domains: List[str]) -> Optional[str]:
    """Simple domain detection from question"""
    q = query.lower()

    # Direct substring match
    for d in known_domains:
        if d in q:
            return d

    # Word-level partial match
    words = re.findall(r'\b[a-z0-9-]+\b', q)
    for word in words:
        for d in known_domains:
            if word == d.split(".")[0]:
                return d

    return None


# ────────────────────────────────────────────────────────────────
# SEMANTIC SEARCH
# ────────────────────────────────────────────────────────────────

def fetch_policy_chunks(query: str, domain: str) -> List[Dict[str, str]]:
    """Find top_k most relevant chunks for the query + domain filter"""
    embedder = get_embedder()
    vector = embedder.encode(query).tolist()

    qdrant = get_qdrant()

    search_filter = Filter(
        must=[FieldCondition(key="domain", match=MatchValue(value=domain))]
    )

    results = qdrant.search(
        collection_name=COLLECTION_NAME,
        query_vector=vector,
        limit=TOP_K,
        query_filter=search_filter,
    )

    return [
        {
            "text": r.payload.get("text", ""),
            "url": r.payload.get("url", domain)  # fallback to domain if no url
        }
        for r in results
    ]


# ────────────────────────────────────────────────────────────────
# ANSWER GENERATION with Ollama
# ────────────────────────────────────────────────────────────────

def generate_answer(
    question: str,
    domain: str,
    scopes: Dict[str, Any],
    chunks: List[Dict[str, str]]
) -> str:
    """Generate natural language answer using Ollama"""

    # Only include active (True) scopes
    scope_facts = "\n".join(
        f"- {k}: {v}"
        for k, v in scopes.items()
        if k not in ("id", "domain", "created_at", "updated_at") and v is True
    )

    context = "\n\n".join(c["text"] for c in chunks)

    prompt = f"""You are a privacy compliance assistant.
Answer ONLY using the information provided below.
If the answer is not present, say "The policy does not explicitly state this."

DOMAIN:
{domain}

POLICY FACTS (BOOLEAN SCOPES):
{scope_facts if scope_facts else "No boolean facts available"}

POLICY TEXT EXCERPTS:
{context}

QUESTION:
{question}

ANSWER:"""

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
            return "❌ Ollama returned no usable answer."

    except requests.exceptions.RequestException as e:
        return f"❌ Ollama request failed: {str(e)}"


# ────────────────────────────────────────────────────────────────
# CLI MODE (for local testing / debugging)
# ────────────────────────────────────────────────────────────────

def main():
    print("🤖 PRIVACY POLICY AI ASSISTANT (CLI mode)")

    if len(sys.argv) > 1:
        question = " ".join(sys.argv[1:])
    else:
        question = input("Ask your privacy question: ").strip()

    if not question:
        print("No question provided.")
        return

    domains = fetch_known_domains()
    domain = extract_domain(question, domains)

    if not domain:
        print("❌ Could not detect domain from question.")
        return

    print(f"📌 Domain detected: {domain}")

    scopes = fetch_policy_scopes(domain)
    if not scopes:
        print("❌ No policy scope data found.")
        return

    chunks = fetch_policy_chunks(question, domain)
    if not chunks:
        print("❌ No relevant policy chunks found.")
        return

    answer = generate_answer(question, domain, scopes, chunks)

    print("\n" + "═" * 60)
    print("FINAL ANSWER:")
    print(answer)
    print("═" * 60)

    # Sources
    print("\nSources:")
    seen = set()
    for i, c in enumerate(chunks, 1):
        url = c["url"]
        if url not in seen:
            seen.add(url)
            print(f"{i}. {url}")


if __name__ == "__main__":
    main()