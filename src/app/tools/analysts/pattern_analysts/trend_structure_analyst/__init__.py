from llm.loader import load_llm
from agents.analysts.pattern_analysts.trend_structure_analyst.prompt import get_trend_structure_analysing_prompt
from langchain.output_parsers import PydanticOutputParser
from models.agent.state.pattern_analysis import TrendStructureAnalysisOutput
from models.agent.state.agent_state import AgentState



def create_trend_structure_analyser_node(llm_config,timeframe):
    llm = load_llm(llm_config)

    def _map_minimim_interval(timeframe):
        interval_map = {
            "htf": ("3 Months","1 Months"),
            "ptf": ("1.5 Month","2 weeks"),
            "ltf": ("12hrs","4hrs")
        }
        return interval_map[timeframe]

    def trend_structure_analyser_node(state:AgentState):

        parser = PydanticOutputParser(pydantic_object=TrendStructureAnalysisOutput)
        phase_interval,bias_interval=_map_minimim_interval(timeframe)
        candle_data=getattr(state,f"{timeframe}_data")
        close_data=candle_data[['Close','Time']]
        prompt=get_trend_structure_analysing_prompt()
        format_prompt=prompt.format(close_data=close_data,format_instructions=parser.get_format_instructions(),minimum_phase_time_interval=phase_interval,minimum_bias_time_interval=bias_interval)
        response=llm.invoke(format_prompt)
        output=parser.parse(response.content)
        
        return {f"{timeframe}_pattern_analysis":{"trend_structure":output}}


    return trend_structure_analyser_node
