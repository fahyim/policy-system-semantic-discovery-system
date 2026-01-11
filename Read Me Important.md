Privacy Policy Semantic Discovery System

This project implements an **end-to-end Privacy Policy Intelligence System** that answers user questions like:

> “Does againstdata.com use my data for ads?”

by combining:
- **PostgreSQL** → factual policy scope data (true / false)
- **Qdrant** → semantic vector search on policy text
- **Ollama (Tiny LLM)** → natural-language explanations
- **Python + Docker Compose** → fully reproducible setup

The system avoids AI hallucination by separating **facts**, **context**, and **explanation**.

User Question
↓
Domain Detection
↓
PostgreSQL (Policy Scopes – Facts)
↓
Qdrant (Semantic Policy Text)
↓
Ollama (Tiny LLM Explanation)


| Service    | Purpose                   | URL |
|------------|--------                   |-----|
| PostgreSQL | Stores policy scope facts | localhost:5432 |
| pgAdmin    | PostgreSQL UI             | http://localhost:5050 |
| Qdrant     | Vector DB + Dashboard     | http://localhost:6333 |
| Ollama     | Local LLM API             | http://localhost:11434 |
| Python API | Backend / CLI tools       | http://localhost:8000 |
| PHP UI     | Optional frontend         | http://localhost:8080 |


### 1️⃣ Build and start all services

```bash
docker compose build
docker compose up -d

2️⃣ Enter the Python container
All scripts must be run inside the Python container:
docker exec -it policy_python bash


📂 Script Execution Order (IMPORTANT)
Run the following scripts in order:
1️⃣ generate_schema.py
What it does
    Reads the privacy scope template
    Dynamically generates PostgreSQL schema
    Creates a table with:
    Auto-increment primary key
    Domain column
    Boolean policy scope columns
    Timestamps
command - python generate_schema.py

2️⃣ policy_discovery.py
What it does
    Discovers privacy policy URLs for domains
    Normalizes and validates policy links
    Saves output as policy_urls.csv
command - python policy_discovery.py

3️⃣ scrape_and_chunk.py
What it does
    Scrapes privacy policy pages
    Cleans HTML content
    Splits large policy text into semantic chunks
    Saves output as policy_chunks.csv
command - python scrape_and_chunk.py

4️⃣ policy_scope_mapper.py
What it does
    Maps policy text to predefined policy scopes
    Inserts true / false values into PostgreSQL
    One row per domain
command - python policy_scope_mapper.py

5️⃣ push_to_qdrant.py
What it does
    Reads policy_chunks.csv
    Generates embeddings using Sentence Transformers
    Pushes vectors + metadata into Qdrant
command - python push_to_qdrant.py

6️⃣ semantic_query.py
What it does
    Accepts a user question
    Detects domain (even without .com)
    Fetches:
    Policy scope facts from PostgreSQL
    Relevant policy text from Qdrant
command - python semantic_query.py

7️⃣ semantic_answer_with_ollama_cli.py ✅ FINAL
What it does
    Combines:
    Factual policy scopes (PostgreSQL)
    Semantic context (Qdrant)
    Sends structured prompt to Ollama
    Generates a human-readable answer using Tiny LLM
command - python semantic_answer_with_ollama_cli.py



| Component  | Responsibility                    |
| ---------- | --------------------------------- |
| PostgreSQL | **Ground truth facts** (Yes / No) |
| Qdrant     | **Contextual policy text**        |
| LLM        | **Explanation only**              |


Verify Services Are Running
    Open in browser:
    1. Qdrant Dashboard → http://localhost:6333/dashboard
    2. pgAdmin → http://localhost:5050
    3. Ollama API → http://localhost:11434/api/tags
    4. Python API Docs → http://localhost:8000/docs


🧩 Notes
Uses Tiny LLM Model to support low-memory systems

✅ Final Outcome
This system:
✔ Scrapes real privacy policies
✔ Extracts structured compliance facts
✔ Performs semantic policy search
✔ Generates explainable AI answers
✔ Runs fully locally using Docker
