from llm.loader import load_llm
from agents.analysts.pattern_analysts.candle_structure_analyst.prompt import get_candle_structure_analysing_prompt
from langchain.output_parsers import PydanticOutputParser
from models.agent.state.pattern_analysis import CandleStickPatterAnalysisOutput
from models.agent.state.agent_state import AgentState


def create_candle_structure_analyser_node(llm_config,timeframe):
    llm = load_llm(llm_config)

    def candle_structure_analyser_node(state:AgentState):
      
        parser = PydanticOutputParser(pydantic_object=CandleStickPatterAnalysisOutput)
        data=getattr(state,f"{timeframe}_data")
        candle_data=data[['Time','Open','Close','Low','High']]
        candle_data=candle_data.tail(5)
        prompt=get_candle_structure_analysing_prompt()
        format_prompt=prompt.format(candle_data=candle_data,format_instructions=parser.get_format_instructions())
        response=llm.invoke(format_prompt)
        output=parser.parse(response.content)
        
        return {f"{timeframe}_pattern_analysis":{"cande_structure":output}}



    return candle_structure_analyser_node
