# Universal Cognitive Memory Layer (UCML)

**A Robust, Multi-Tiered Memory Middleware for AI Agents.**

The UCML bridges the gap between raw data storage and cognitive reasoning. It provides AI agents with a "Human-like" memory system by synchronizing information across three distinct layers: **Episodic** (Logbook), **Relational** (Knowledge Graph), and **Associative** (Vector Context).

---

## 🚀 Features

- **The Memory Triad**:
    - **Episodic Layer (MongoDB)**: Immutable, chronological logs of all interactions.
    - **Relational Layer (Neo4j)**: Knowledge graph mapping entities and relationships.
    - **Associative Layer (ChromaDB)**: Vector embeddings for semantic context retrieval.
- **Cognitive Controller**: An LLM-driven "Brain" that decides *how* to store information (`ADD`, `APPEND`, `UPDATE`) before writing it.
- **LLM Agnostic**: Built to work with **Local LLMs** (Ollama/Llama 3.2) but compatible with OpenAI/Anthropic via `instructor`.
- **Hybrid RAG**: Retrieves answers by combining Vector Search (Semantic) with Graph Traversal (Structural).
- **Robust Fallbacks**: Automatically switches to In-Memory Mocks if databases or dependencies are unavailable (e.g., Python environment issues).

---

## 🛠️ Prerequisites

- **Python 3.10+** (Tested on Python 3.14)
- **Ollama** (Running locally, default port `11434`)
    - Recommended Model: `llama3.2:3b`
    - Run: `ollama run llama3.2:3b`
- **(Optional) Database Services**:
    - MongoDB Atlas or Local Instance
    - Neo4j Desktop or Docker Container
    - *Note: The system will run in Mock Mode if these are not provided.*

---

## 📦 Installation

1.  **Clone the Repository** and navigate to the project:
    ```bash
    cd memory_layer
    ```

2.  **Set up Virtual Environment**:
    ```bash
    python3 -m venv .venv
    source .venv/bin/activate
    ```

3.  **Install Dependencies**:
    ```bash
    pip install -r requirements.txt
    ```

4.  **Configuration**:
    Create a `.env` file in the root directory (see `.env.example` or below):
    ```env
    # Database Config (Optional - will fallback if missing)
    MONGO_URI=mongodb+srv://...
    MONGO_DB_NAME=ucml_memory
    NEO4J_URI=neo4j://127.0.0.1:7687
    NEO4J_USER=neo4j
    NEO4J_PASSWORD=password

    # LLM Config (Ollama)
    OLLAMA_BASE_URL=http://localhost:11434/v1
    LLM_MODEL=llama3.2:3b
    OPENAI_API_KEY=ollama
    ```

---

## 🏃 Usage

Run the main demonstration script to verify the entire pipeline (Ingestion -> Storage -> Retrieval):

```bash
python3 src/main.py
```

### What to Expect
1.  **Phase 1 (Ingestion)**: The system will process 4 sample inputs about itself. You will see the Controller deciding actions (e.g., `Decision: APPEND`) and generating IDs.
2.  **Phase 2 (Retrieval)**: It will answer the query *"What is Neo4j used for?"* by combining context retrieved from the mock/real databases.

---

## 🏗️ Architecture

For a deep dive into the High-Level and Low-Level Design, please refer to [architecture.md](./architecture.md).

### Directory Structure
```
memory_layer/
├── src/
│   ├── controller.py   # LLM Logic & Decision Engine
│   ├── database.py     # Database Adapter (Mongo/Neo4j/Chroma + Mocks)
│   ├── models.py       # Pydantic Data Contracts
│   ├── retrieval.py    # Hybrid RAG Orchestrator
│   └── main.py         # Entry Point & Demo
├── requirements.txt
├── architecture.md
└── README.md
```
