from fastapi import FastAPI
from pydantic import BaseModel

# Try importing everything you need - comment out one by one if it fails
# from semantic_answer_with_ollama import (
#     # fetch_known_domains,
#     # extract_domain,
#     # fetch_policy_scopes,
#     # fetch_policy_chunks,
#     # generate_answer
# )

app = FastAPI(title="Test Imports")

@app.get("/")
async def root():
    return {"message": "If you see this → imports are ok"}