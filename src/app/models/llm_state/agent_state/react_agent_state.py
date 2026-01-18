from typing import Annotated,Sequence, TypedDict
from langgraph.graph.message import add_messages
from langchain_core.messages import BaseMessage
from typing import List


class ReactAgentState(TypedDict):
    """The state of the agent."""
    messages: List[BaseMessage]
    current_tool_calls:int=0
    max_tool_calls:int

__all__=["ReactAgentState"]