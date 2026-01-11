from pydantic import BaseModel, Field
from typing import List, Literal, Dict, Any, Optional
from datetime import datetime

class MemoryAction(BaseModel):
    """The atomic decision for the memory layer."""
    action: Literal["ADD", "APPEND", "UPDATE", "NO_OP"] = "ADD"
    importance: Optional[int] = Field(default=5, ge=1, le=10, description="Priority for vector indexing")
    category: Optional[str] = Field(default="General", description="Dynamic category")
    entities: Optional[List[Any]] = Field(default=[], description="List of entities")
    summary: Optional[str] = Field(default="", description="Condensed version")
    reasoning: Optional[str] = Field(default="", description="Why this action was chosen")

class MemoryUnit(BaseModel):
    """The generic storage object."""
    content: str
    metadata: Dict[str, Any] = Field(default_factory=dict)
    timestamp: str = Field(default_factory=lambda: datetime.utcnow().isoformat())
    
class EpisodicLog(BaseModel):
    """Schema for raw logs in MongoDB."""
    content: str
    metadata: Dict[str, Any]
    timestamp: str
    category: str

class RelationalNode(BaseModel):
    """Schema for graph nodes in Neo4j."""
    label: str
    properties: Dict[str, Any]

class SemanticEntry(BaseModel):
    """Schema for vector entries."""
    id: str
    embedding: Optional[List[float]] = None
    document: str
    metadata: Dict[str, Any]
