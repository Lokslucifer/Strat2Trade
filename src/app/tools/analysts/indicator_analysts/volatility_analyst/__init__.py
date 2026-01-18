from llm import load_llm,LLMRetryWrapper
from agents.analysts.indicator_analysts.volatility_analyst.prompt import get_volatility_indicator_analysing_prompt
from langchain.output_parsers import PydanticOutputParser
from models.agent.state.indicator_analysis import IndicatorAnalysisOutput
from models.agent.state.agent_state import AgentState
from enums.agent.state import TimeFrame
from langchain_core.tools import tool



def create_volatility_indicators_analyser_tool(llm_config, indicators_list):
    llm = load_llm(llm_config)

    @tool
    def volatility_indicators_analysing_tool(state: AgentState, time_frame: TimeFrame):

        cache_key = f"{time_frame}_volatility_indicators_analysis"

        # Prevent duplicate calls
        if state.tool_used.get(cache_key):
            return {
                "status": "failed",
                "message": "Tool already called previously. Skipping."
            }

        # Return cached result
        if cache_key in state.tool_cache:
            return state.tool_cache[cache_key]

        # Parser and indicator data
        parser = PydanticOutputParser(pydantic_object=IndicatorAnalysisOutput)
        indicators_data = getattr(state, f"{time_frame}_indicators_data")
        req_indicators_data = indicators_data[indicators_list]

        # Prompt building
        prompt = get_volatility_indicator_analysing_prompt()
        format_prompt = prompt.format(
            indicators_data=req_indicators_data,
            indicators_list=indicators_list,
            format_instructions=parser.get_format_instructions()
        )

        # LLM call with retry wrapper
        output = LLMRetryWrapper.call(
            llm=llm,
            context=format_prompt,
            schema_validator=parser
        )

        # Structure result
        output_json = {
            "status": "success",
            "data": output.model_dump()
        }

        # Cache result
        state.tool_cache[cache_key] = output_json
        state.tool_used[cache_key] = True

        return output_json

    return volatility_indicators_analysing_tool
