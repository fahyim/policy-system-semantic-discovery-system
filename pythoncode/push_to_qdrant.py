import pandas as pd
from qdrant_client import QdrantClient
from qdrant_client.http import models
from sentence_transformers import SentenceTransformer

print("STARTING QDRANT INGESTION")

# 1️⃣ Load policy chunks CSV
df = pd.read_csv("policy_chunks.csv")
print(f"Total chunks to insert: {len(df)}")

# 2️⃣ Initialize embedding model
model = SentenceTransformer('all-MiniLM-L6-v2')  # lightweight, fast model

# 3️⃣ Connect to Qdrant (from Docker Compose)
qdrant = QdrantClient(
    url="http://qdrant:6333" 
)

# 4️⃣ Create collection if not exists
collection_name = "policy_chunks"
qdrant.recreate_collection(
    collection_name=collection_name,
    vectors_config=models.VectorParams(size=384, distance=models.Distance.COSINE)
)

# 5️⃣ Iterate over CSV and push vectors
for idx, row in df.iterrows():
    text = row["text"]
    embedding = model.encode(text).tolist()  # convert to list

    payload = {
        "domain": row["domain"],
        "url": row["url"],
        "chunk_index": row["chunk_index"],
        "text": row["text"]
    }

    qdrant.upsert(
        collection_name=collection_name,
        points=[
            models.PointStruct(
                id=idx + 1,
                vector=embedding,
                payload=payload
            )
        ]
    )

print("QDRANT INGESTION COMPLETED ✅")
