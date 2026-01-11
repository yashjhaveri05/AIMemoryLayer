import os
import sys
from dotenv import load_dotenv
from controller import CognitiveController
from retrieval import MemoryRetriever
from database import StorageManager

# Add src to path if running directly
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

def demo():
    print("--- Universal Cognitive Memory Layer (UCML) Demo ---")
    
    # Initialize
    try:
        storage = StorageManager()
        controller = CognitiveController(storage_manager=storage)
        retriever = MemoryRetriever(storage_manager=storage)
    except Exception as e:
        print(f"Initialization Failed: {e}")
        return

    # Simulate Inputs
    inputs = [
        "I am learning about the Universal Cognitive Memory Layer architecture today.",
        "MongoDB is used for the Episodic Layer as a logbook.",
        "Neo4j handles the Relational Layer for knowledge graphs.",
        "The VectorDB (Chroma) provides associative context retrieval."
    ]

    print("\n[Phase 1: Memory Ingestion]")
    for inp in inputs:
        print(f"> Input: {inp}")
        result = controller.process_input(inp)
        print(f"  Result: {result}")
        print("-" * 30)

    print("\n[Phase 2: Retrieval]")
    query = "What is Neo4j used for?"
    print(f"> Query: {query}")
    answer = retriever.retrieve(query)
    print(f"\n> Answer: {answer}")
    
    # Cleanup
    controller.close()

if __name__ == "__main__":
    load_dotenv()
    demo()
