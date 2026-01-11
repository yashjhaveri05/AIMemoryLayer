import os
import json
from typing import List, Dict, Any
from database import StorageManager
from controller import CognitiveController
# Reuse controller for LLM access or create new instance? 
# Better to pass storage manager.

class MemoryRetriever:
    def __init__(self, storage_manager: StorageManager):
        self.storage = storage_manager
        # We can reuse the cognitive controller's client setup or similar if needed for re-ranking
        # For straightforwardness, importing CognitiveController to use its client is circular if top-level.
        # We'll just define a simple LLM helper or assume we pass it in.
        # Let's instantiate a lightweight client here properly later or reuse.
        from openai import OpenAI
        import instructor
        
        base_url = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434/v1")
        self.model_name = os.getenv("LLM_MODEL", "llama3.2:3b")

        self.client = instructor.patch(
            OpenAI(
                base_url=base_url,
                api_key="ollama"
            ),
            mode=instructor.Mode.JSON # or MD_JSON, but simplified for now
        )

    def retrieve(self, query: str) -> str:
        """
        Executes the Hybrid RAG workflow.
        """
        print(f"Retrieving for query: {query}")
        
        # 1. Semantic Search (VectorDB)
        # Query for slightly more results to allow for filtering
        vector_results = self.storage.vector_search(query, n_results=5)
        # Results structure from chromadb: {'ids': [[...]], 'metadatas': [[...]], ...}
        
        ids = vector_results['ids'][0] if vector_results['ids'] else []
        metadatas = vector_results['metadatas'][0] if vector_results['metadatas'] else []
        
        print(f"Vector search found {len(ids)} candidates.")

        # 2. Hydration (Initial) - Get full docs to find entities
        # We need the entities mentioned in these memories to expand via graph.
        first_pass_docs = self.storage.get_episodic_content(ids)
        
        # Extract entities from these docs
        candidate_entities = []
        for doc in first_pass_docs:
            meta = doc.get("metadata", {})
            ents = meta.get("entities", [])
            # Validating format structure from controller (list of dicts)
            for e in ents:
                if isinstance(e, dict) and "name" in e:
                    candidate_entities.append(e["name"])
        
        candidate_entities = list(set(candidate_entities))
        print(f"identified key entities: {candidate_entities}")

        # 3. Graph Traversal (Neo4j)
        # Find related context/concepts
        graph_context = []
        if candidate_entities:
            # Traversal returns [{'source':..., 'context':..., 'target':...}]
            graph_data = self.storage.graph_traversal(candidate_entities)
            for item in graph_data:
                # Construct a readable string
                graph_context.append(f"{item['source']} is related to {item['target']} via context: {item['context']}")
        
        print(f"Graph traversal found {len(graph_context)} connections.")

        # 4. Synthesis / Answer Generation
        # Combine vector docs + graph context
        
        context_block = "\n-- MEMORY FRAGMENTS (Vector) --\n"
        for doc in first_pass_docs:
            context_block += f"- [{doc.get('timestamp')}] {doc.get('content')} (Type: {doc.get('category')})\n"
            
        context_block += "\n-- RELATED KNOWLEDGE (Graph) --\n"
        for gc in graph_context[:10]: # Limit to avoid bloat
            context_block += f"- {gc}\n"

        # Ask LLM to answer based on this
        response = self.client.chat.completions.create(
            model=self.model_name,
            messages=[
                {"role": "system", "content": "You are a helpful assistant with access to a memory stream. Answer the user query using the provided context."},
                {"role": "user", "content": f"Context:\n{context_block}\n\nQuery: {query}"}
            ]
        )
        
        final_answer = response.choices[0].message.content
        return final_answer
