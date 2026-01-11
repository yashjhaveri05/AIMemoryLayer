# UCML Architecture & Design Documentation

## 1. System Architecture ( The "What" )

The **Universal Cognitive Memory Layer (UCML)** is a robust middleware system designed to give AI agents a tiered, human-like memory structure. It bridges the gap between raw data storage and cognitive reasoning by synchronizing information across three distinct layers.

### The Storage Triad
| Tier | Technology | Cognitive Function | Description |
| :--- | :--- | :--- | :--- |
| **Episodic** | **MongoDB** | **The Logbook** | Stores the "Movie Reel" of experience. Immutable, chronological logs of exactly what happened, when, and the raw content. |
| **Relational**| **Neo4j** | **The Knowledge Graph** | Stores "Facts" and "Connections". Maps how entities relate (e.g., `(User)-[:WORKS_ON]->(Project)`), allowing for structured reasoning. |
| **Associative**| **VectorDB** | **The Intuition** | Stores "Context". Uses mathematical embeddings to find Concept A is similar to Concept B, even if they share no keywords. |

---

## 2. High-Level Design (HLD - The "Flow")

The system operates in two main phases: **Ingestion** (Learning) and **Retrieval** (Remembering).

### Phase 1: Ingestion Pipeline (Cognitive Review)
1.  **Input**: User sends a natural language message.
2.  **Cognitive Controller (The "Brain")**:
    *   The **Cognitive Controller** intercepts the message before storage.
    *   It prompts a Local LLM (Ollama/Llama 3.2) to analyze the input.
    *   The LLM enforces a **Pydantic Contract** (JSON Schema) to decide an **Action** (`ADD`, `APPEND`, `UPDATE`, `NO_OP`) and extract **Metadata** (Entities, Category, Importance).
3.  **Distribution**:
    *   The **Storage Manager** takes this structured decision and writes to all three databases in parallel:
        *   *Mongo*: Writes the `EpisodicLog` with a timestamp.
        *   *Neo4j*: Merges nodes for extracted Entities and links them to a central Context node.
        *   *Chroma*: Embeds the summary/content and indexes it for semantic search.

### Phase 2: Retrieval Pipeline (Hybrid RAG)
1.  **Query**: User asks a question.
2.  **Vector Search**: The system queries ChromaDB to find the top 5 most semantically relevant memory fragments.
3.  **Graph Expansion**: The system extracts "Entities" from those fragments and asks Neo4j: *"What else is related to these things?"* to gather 2nd-order context.
4.  **Synthesis**: The LLM receives the original query + Vector Context + Graph Context and generates a final, informed answer.

---

## 3. Low-Level Design (LLD - The "Code")

The codebase relies on strict separation of concerns using Data Contracts.

### A. Data Contracts (`src/models.py`)
This file defines the "Agreement" between the text-based LLM and the code-based Databases.
*   **`MemoryAction`**: The structure the LLM *must* output. It forces the LLM to categorize its thoughts into strict JSON (Action, Importance, Entities). We relax validation here (Default values) to support smaller, less precise Local LLMs.
*   **`EpisodicLog` / `RelationalNode`**: Strict schemas for the databases to ensure data integrity.

### B. The Controller (`src/controller.py`)
*   **Class**: `CognitiveController`
*   **Responsibility**: LLM Wrapper / Decision Engine.
*   **Key Detail**: It uses the `instructor` library to patch the OpenAI/Ollama client. This allows us to treat the LLM as a function that returns a Python Object (`MemoryAction`) instead of a unstructured string.
*   **Robustness**: It implements `try/except` blocks to handle cases where the Local LLM fails to generate valid JSON, engaging a "Fallback" mode to ensure the system never crashes on bad input.

### C. The Storage Manager (`src/database.py`)
*   **Class**: `StorageManager`
*   **Responsibility**: Database Adapter / Facade.
*   **Key Detail**: It implements the **Adapter Pattern**. It abstracts away the complexity of 3 different database drivers (PyMongo, Neo4j Driver, ChromaDB Client). The rest of the app just calls `storage.log_episode()`.
*   **Resilience**: It includes a "Mock Fallback" system. If it detects a database is missing (or if Python environment issues block a library like `chromadb`), it automatically hot-swaps the real database for an In-Memory Mock class to keep the application running.

### D. The Retriever (`src/retrieval.py`)
*   **Class**: `MemoryRetriever`
*   **Responsibility**: Orchestrator.
*   **Key Detail**: It implements the "Hybrid RAG" logic. It manually stitches together the results from the Vector Search and the Graph Traversal before feeding them into the final LLM prompt.
