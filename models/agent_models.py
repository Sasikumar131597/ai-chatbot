# models/agent_models.py
from datetime import datetime, timezone  # Add timezone
from typing import Any, Dict, List, Optional

from pydantic import BaseModel
from sqlmodel import Field, SQLModel


# Database model
class AgentLog(SQLModel, table=True):
    __tablename__ = "agent_logs"

    id: Optional[int] = Field(default=None, primary_key=True)
    session_id: Optional[str] = None
    agent_name: str
    action: str
    details: Optional[str] = None  # JSON string
    timestamp: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )  # FIXED


# Pydantic models (not database tables)
class AgentState(BaseModel):
    """State passed between agents"""

    session_id: str
    user_id: str
    messages: List[str]
    context: Dict[str, Any] = {}
    current_step: str = "GREETING"
    cart: List[str] = []


class AgentResponse(BaseModel):
    """Standard response from any agent"""

    status: str  # SUCCESS, FAILURE, PARTIAL
    message: str
    data: Optional[Dict[str, Any]] = None
    next_action: Optional[str] = None
