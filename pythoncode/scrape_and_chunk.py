import pandas as pd
import requests
from bs4 import BeautifulSoup
import nltk

nltk.download('punkt')

CHUNK_SIZE = 200  # words per chunk

print("STARTING POLICY SCRAPER AND CHUNKER")

# Load URLs
df = pd.read_csv("policy_urls.csv")

all_chunks = []

for _, row in df.iterrows():
    domain = row["domain"]
    urls = [row.get("privacy_url"), row.get("terms_url")]

    for url in urls:
        if pd.isna(url) or url == "None":
            continue

        try:
            response = requests.get(url, timeout=10)
            soup = BeautifulSoup(response.text, "html.parser")

            # Remove scripts, styles
            for script in soup(["script", "style"]):
                script.decompose()

            text = soup.get_text(separator=" ")
            words = text.split()
            
            # Chunking
            for i in range(0, len(words), CHUNK_SIZE):
                chunk_text = " ".join(words[i:i+CHUNK_SIZE])
                all_chunks.append({
                    "domain": domain,
                    "url": url,
                    "chunk_index": i // CHUNK_SIZE + 1,
                    "text": chunk_text
                })

        except Exception as e:
            print(f"⚠️ Skipped {url} ({e.__class__.__name__})")

# Save chunks to CSV (ready for Qdrant ingestion)
pd.DataFrame(all_chunks).to_csv("policy_chunks.csv", index=False)
print("SCRAPING AND CHUNKING COMPLETED → policy_chunks.csv created")
