from llm.loader import load_llm
from agents.decision_makers.trade_manager.position_manager.prompt import get_position_managing_prompt
from langchain.output_parsers import PydanticOutputParser
from models.agent.state.agent_output import PositionManagerDecisionOutput,TradeManagerOutput
from models.agent.state.agent_state import AgentState



def create_position_manager_node(llm_config):
    llm = load_llm(llm_config)


    def position_manager_node(state:AgentState):
        parser = PydanticOutputParser(pydantic_object=PositionManagerDecisionOutput)
        prompt=get_position_managing_prompt()

        trade_setup_info=state.manager_state.trade_setup.model_dump()

        indicators_analysis={}
        for key,val in state.ptf_indicators_analysis.items():
                indicators_analysis[key]=val.model_dump()

        trend_structure_analysis={"Primary Time Frame(1 Day)":state.ptf_pattern_analysis['trend_structure'].model_dump()}
        lookback_window=state.manager_state.lookback_window
        holding_info=state.manager_state.active_holding.model_dump()

        format_prompt=prompt.format(trade_setup_info=trade_setup_info,lookback_window=lookback_window,holding_info=holding_info,trend_structure_analysis=trend_structure_analysis,indicators_analysis=indicators_analysis,format_instructions=parser.get_format_instructions())
        response=llm.invoke(format_prompt)
        output=parser.parse(response.content)
        manager_output=TradeManagerOutput(position_decision=output)
        state.manager_state.trade_manager_output=manager_output
        return state


    return position_manager_node
