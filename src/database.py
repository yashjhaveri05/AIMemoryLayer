import os
from typing import List, Dict, Any, Optional
from pymongo import MongoClient
# Monkey patch for Pydantic v2 compatibility with older ChromaDB (attempted)
# Falling back to Mock if this fails or environment is unstable
try:
    import pydantic
    from pydantic import BaseSettings
except ImportError:
    try:
        import pydantic_settings
        import pydantic
        pydantic.BaseSettings = pydantic_settings.BaseSettings
    except ImportError:
        pass

# Try importing ChromaDB, fallback to Mock if it fails
USE_MOCK_VECTOR = False
try:
    import chromadb
    from chromadb.config import Settings
except Exception as e:
    print(f"WARNING: specialized vector db load failed ({e}). Using In-Memory Mock.")
    USE_MOCK_VECTOR = True

class MockVectorCollection:
    def __init__(self):
        self.data = []
    
    def add(self, documents, metadatas, ids):
        for doc, meta, id_ in zip(documents, metadatas, ids):
            self.data.append({"id": id_, "doc": doc, "meta": meta})
            
    def query(self, query_texts, n_results=5):
        # specific mock behavior for demo inputs
        ids_list = []
        metas_list = []
        for q in query_texts:
            # simple keyword matching for demo
            matches = [d for d in self.data if any(w in d['doc'].lower() for w in q.lower().split())]
            if not matches and self.data:
                matches = self.data # Return all if no keyword match (fallback)
            
            top_n = matches[:n_results]
            ids_list.append([m['id'] for m in top_n])
            metas_list.append([m['meta'] for m in top_n])
            
        return {'ids': ids_list, 'metadatas': metas_list}


class StorageManager:
    def __init__(self):
        # 1. MongoDB (Episodic)
        self.mongo_uri = os.getenv("MONGO_URI")
        self.db_name = os.getenv("MONGO_DB_NAME", "ucml_memory")
        try:
            self.mongo_client = MongoClient(self.mongo_uri, serverSelectionTimeoutMS=2000)
            # Check connection? No, lazy.
            self.mongo_db = self.mongo_client[self.db_name]
            self.episodic_collection = self.mongo_db["episodic_logs"]
            self.mongo_available = True
        except Exception:
            self.mongo_available = False
            print("WARNING: MongoDB not available.")

        # 2. Neo4j (Relational)
        self.neo4j_uri = os.getenv("NEO4J_URI")
        self.neo4j_user = os.getenv("NEO4J_USER", "neo4j")
        self.neo4j_password = os.getenv("NEO4J_PASSWORD")
        try:
            self.neo4j_driver = GraphDatabase.driver(
                self.neo4j_uri, auth=(self.neo4j_user, self.neo4j_password)
            )
            self.neo4j_available = True
        except Exception:
            self.neo4j_available = False
            print("WARNING: Neo4j not available.")

        # 3. ChromaDB (Associative)
        if not USE_MOCK_VECTOR:
            try:
                self.chroma_path = os.getenv("CHROMA_DB_PATH", "./chroma_db")
                self.chroma_client = chromadb.PersistentClient(path=self.chroma_path)
                self.vector_collection = self.chroma_client.get_or_create_collection(name="associative_memory")
            except Exception as e:
                print(f"Chroma init failed: {e}. Switching to Mock.")
                self.vector_collection = MockVectorCollection()
        else:
            self.vector_collection = MockVectorCollection()


    def log_episode(self, unit: EpisodicLog) -> str:
        """Logs a raw event into MongoDB."""
        if self.mongo_available:
            try:
                result = self.episodic_collection.insert_one(unit.model_dump())
                return str(result.inserted_id)
            except Exception as e:
                print(f"Mongo Insert Error: {e}")
                return "mock_mongo_id"
        return "mock_mongo_id"

    def add_graph_nodes(self, entities: List[Dict[str, str]], context_summary: str):
        """
        Adds entities to Neo4j and links them to a context node.
        Entities structure: [{'name': 'Oracle', 'type': 'Org'}]
        """
        query = """
        MERGE (c:Context {summary: $summary})
        WITH c
        UNWIND $entities as entity
        MERGE (e:Entity {name: entity.name})
        ON CREATE SET e.type = entity.type
        MERGE (e)-[:MENTIONED_IN]->(c)
        """
        if self.neo4j_available:
            try:
                with self.neo4j_driver.session() as session:
                    session.run(query, entities=entities, summary=context_summary)
            except Exception as e:
                print(f"Neo4j Error: {e}")
        else:
            print(f"[Mock Neo4j] Would add {len(entities)} entities.")

    def store_vector(self, text: str, metadata: Dict[str, Any], id: str):
        """Stores the semantic embedding in ChromaDB."""
        self.vector_collection.add(
            documents=[text],
            metadatas=[metadata],
            ids=[id]
        )

    def vector_search(self, query: str, n_results: int = 5):
        """Semantic search in ChromaDB."""
        results = self.vector_collection.query(
            query_texts=[query],
            n_results=n_results
        )
        return results

    def graph_traversal(self, entity_names: List[str]):
        """Finds related concepts for given entities in Neo4j."""
        query = """
        MATCH (e:Entity)-[:MENTIONED_IN]->(c:Context)<-[:MENTIONED_IN]-(related:Entity)
        WHERE e.name IN $names
        RETURN e.name as source, c.summary as context, related.name as target
        LIMIT 20
        """
        if self.neo4j_available:
            try:
                with self.neo4j_driver.session() as session:
                    result = session.run(query, names=entity_names)
                    return [record.data() for record in result]
            except Exception as e:
                print(f"Neo4j Query Error: {e}")
                return []
        return []

    def get_episodic_content(self, doc_ids: List[str]):
        """Retrieves full documents from MongoDB."""
        if not self.mongo_available:
            return []
        from bson.objectid import ObjectId
        ids = [ObjectId(did) for did in doc_ids if ObjectId.is_valid(did)]
        cursor = self.episodic_collection.find({"_id": {"$in": ids}})
        return list(cursor)

    def close(self):
        if self.mongo_available:
            self.mongo_client.close()
        if self.neo4j_available:
            self.neo4j_driver.close()
