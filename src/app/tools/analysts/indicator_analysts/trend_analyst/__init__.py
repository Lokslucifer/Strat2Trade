from llm import load_llm,LLMRetryWrapper
from agents.analysts.indicator_analysts.trend_analyst.prompt import get_trend_indicator_analysing_prompt
from langchain.output_parsers import PydanticOutputParser
from models.agent.state.indicator_analysis import IndicatorAnalysisOutput
from models.agent.state.agent_state import AgentState
from typing import Literal
from langchain_core.tools import tool
from enums.agent.state import TimeFrame

def create_trend_indicators_analyser_tool(llm_config, data, req_indicators_list):
    llm = load_llm(llm_config)

    @tool
    def trend_indicators_analysing_tool(state: AgentState, time_frame: TimeFrame):

        cache_key = f"{time_frame}_trend_indicators_analysis"

        # Prevent duplicate use
        if state.tool_used.get(cache_key):
            return {
                "status": "failed",
                "message": "Tool already called previously. Skipping."
            }

        # Return cached result if available
        if cache_key in state.tool_cache:
            return state.tool_cache[cache_key]

        # Prepare parser and data
        parser = PydanticOutputParser(pydantic_object=IndicatorAnalysisOutput)
        indicators_data = getattr(data, f"{time_frame}_indicators_data")

        # Slice only required indicators
        req_indicators_data = indicators_data[req_indicators_list]

        # Build prompt
        prompt = get_trend_indicator_analysing_prompt()
        format_prompt = prompt.format(
            indicators_data=req_indicators_data,
            indicators_list=req_indicators_list,
            format_instructions=parser.get_format_instructions()
        )

        output=LLMRetryWrapper.call(llm=llm,context=format_prompt,schema_validator=parser)

        # Save & return
        output_json = {
            "status": "success",
            "data": output.model_dump()
        }

        state.tool_cache[cache_key] = output_json
        state.tool_used[cache_key] = True

        return output_json

    return trend_indicators_analysing_tool
