import os
import instructor
from openai import OpenAI
from typing import Dict, Any, List
from models import MemoryAction, EpisodicLog
from database import StorageManager

class CognitiveController:
    def __init__(self, storage_manager: StorageManager = None):
        self.storage = storage_manager or StorageManager()
        
        base_url = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434/v1")
        model = os.getenv("LLM_MODEL", "llama3.2:3b")
        self.model_name = model

        # Instructor with OpenAI client pointing to Ollama
        self.client = instructor.patch(
            OpenAI(
                base_url=base_url,
                api_key="ollama" 
            ),
            mode=instructor.Mode.JSON
        )

    def decide_action(self, input_text: str, context: List[str] = []) -> MemoryAction:
        """
        Uses LLM to analyze the input and decide the memory action.
        """
        # ... prompt construction ...
        prompt = f"""
        Analyze the following input: "{input_text}"
        
        Context from working memory: {context}
        
        Determine the appropriate action (ADD, APPEND, UPDATE, NO_OP).
        Extract entities, category, importance, and a summary.
        """
        
        try:
            return self.client.chat.completions.create(
                model=self.model_name,
                response_model=MemoryAction,
                max_retries=2,
                messages=[
                    {"role": "system", "content": "You are the cognitive center of an AI memory system. output JSON."},
                    {"role": "user", "content": prompt}
                ]
            )
        except Exception as e:
            print(f" LLM Generation Failed ({e}). Returning Fallback Action.")
            return MemoryAction(action="ADD", summary=f"Raw input: {input_text[:20]}...", reasoning="Fallback due to LLM error")

    def process_input(self, input_text: str) -> str:
        """
        Main entry point. Decides action and routes to storage layers.
        """
        # 1. Cognitive Review
        decision = self.decide_action(input_text)
        print(f"Decision: {decision.action} | Importance: {decision.importance} | Category: {decision.category}")
        
        if decision.action == "NO_OP":
            return "Ignored (NO_OP)."

        # 2. Execute Action
        # For MVP, ADD/APPEND/UPDATE all involve logging and indexing, 
        # but the meaningful difference is in how we might query or link them later.
        # Here we uniformly store them but could add logic specific to updates (e.g. finding old records).
        
        # A. Episodic (Mongo)
        log = EpisodicLog(
            content=input_text,
            metadata={
                "action": decision.action,
                "importance": decision.importance,
                "entities": decision.entities,
                "summary": decision.summary
            },
            timestamp=decision.model_dump().get("timestamp", ""), 
            category=decision.category or "General"
        )
        # Note: EpisodicLog needs timestamp. models.py definition required it. 
        # Let's fix models.py if needed or just generate it here. 
        # Actually MemoryUnit has default factory, EpisodicLog didnt in my previous file. 
        # I will use datetime.utcnow().isoformat()
        from datetime import datetime
        log.timestamp = datetime.utcnow().isoformat()
        
        doc_id = self.storage.log_episode(log)
        
        # B. Relational (Neo4j)
        self.storage.add_graph_nodes(decision.entities, decision.summary)
        
        # C. Associative (Chroma)
        self.storage.store_vector(
            text=f"{decision.summary} | {input_text}",
            metadata={"mongo_id": doc_id, "category": decision.category, "action": decision.action},
            id=doc_id
        )
        
        return f"Processed as {decision.action}. ID: {doc_id}"

    def close(self):
        self.storage.close()
