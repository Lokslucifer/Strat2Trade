from pydantic import BaseModel
from typing import Dict,Any



class WithReasoning(BaseModel):
    """Base class for any model that requires a 'reasoning' justification."""
    reasoning: str



class ToolCall(BaseModel):
    tool_name: str
    args: Dict[str, Any]  # keyword arguments