from typing import List, Union, Optional, Literal
from pydantic import BaseModel, ConfigDict, Field
import pandas as pd
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage, ToolMessage
from typing import TypedDict, Annotated, Sequence
import operator
# ========== TOOL CALL ARGUMENT SCHEMAS ==========

class FetchNewsByQueryArg(BaseModel):
    query: str
    past_period_limit: str


class FetchNewsByTopicArg(BaseModel):
    topic: str
    past_period_limit: str


# ========== TOOL CALL STRUCTURE ==========

class ToolCall(BaseModel):
    tool_name: Literal["Fetch News By Query", "Fetch News By Topic"]
    arguments: Union[FetchNewsByQueryArg, FetchNewsByTopicArg]




# ========== AGENT RESULT WRAPPER ==========

class ReactOutput(BaseModel):

    result:Optional[SocialDeviationAnalysisOutput]=None
    tool_call:Optional[ToolCall]=None


# ========== RESEARCH / AGENT STATE ==========

class ResearchState(TypedDict):
    messages: Annotated[Sequence[Union[ReactOutput,str]], operator.add]
    commodity_info:str
    technical_deviation_analysis:str
    search_queries: list[str]
    search_results: list[dict]
    current_call_count: int
    max_call_count:int
    final_answer: SocialDeviationAnalysisOutput



# class ResearchState(BaseModel):
#     """State management model for the Social Deviation Analyst Agent."""

#     model_config = ConfigDict(arbitrary_types_allowed=True)

#     technical_deviational_analysis: str
#     search_query: List[str] = Field(default_factory=list)
#     messages:List[str,]
#     max_tool_calls: int
#     current_tool_calls: int = 0
#     result: Optional[Result] = None
#     search_result:Optional[pd.DataFrame]=None

#     def can_call_tool(self) -> bool:
#         """Check if the agent can call more tools."""
#         return self.current_tool_calls < self.max_tool_calls

#     def increment_tool_call(self):
#         """Increment tool call counter safely."""
#         self.current_tool_calls += 1
