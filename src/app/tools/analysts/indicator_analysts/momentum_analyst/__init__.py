from llm.loader import load_llm
from llm.error_handler import LLMRetryWrapper
from agents.analysts.indicator_analysts.momentum_analyst.prompt import get_momentum_indicator_analysing_prompt
from langchain.output_parsers import PydanticOutputParser
from models.agent.state.indicator_analysis import IndicatorAnalysisOutput
from models.agent.state.agent_state import AgentState
from enums.agent.state import TimeFrame
from langchain_core.tools import tool


def create_momentum_indicators_analyser_tool(llm_config, req_indicators_list):
    llm = load_llm(llm_config)

    @tool
    def momentum_indicators_analysing_tool(state: AgentState, time_frame: TimeFrame):

        cache_key = f"{time_frame}_momentum_indicators_analysis"

        # Prevent duplicate tool use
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
        indicators_data = getattr(state, f"{time_frame}_indicators_data")

        # Slice only required indicators
        req_indicators_data=indicators_data[req_indicators_list]

        # Build prompt
        prompt = get_momentum_indicator_analysing_prompt()
        format_prompt = prompt.format(
            indicator_data=req_indicators_data,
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

    return momentum_indicators_analysing_tool
