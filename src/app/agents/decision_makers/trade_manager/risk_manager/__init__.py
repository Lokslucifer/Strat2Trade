from llm.loader import load_llm
from agents.decision_makers.trade_manager.risk_manager.prompt import get_risk_managing_prompt
from langchain.output_parsers import PydanticOutputParser
from models.agent.state.agent_output import ExitTriggerUpdate,TradeManagerOutput
from models.agent.state.agent_state import AgentState



def create_risk_manager_node(llm_config):
    llm = load_llm(llm_config)


    def risk_manager_node(state:AgentState):
        parser = PydanticOutputParser(pydantic_object=ExitTriggerUpdate)
        prompt=get_risk_managing_prompt()

        trade_setup_info=state.manager_state.trade_setup.model_dump()
        position_manager_analysis=state.manager_state.trade_manager_output.position_decision.model_dump()
        current_market_price=state.real_time_price

        req_indicators=["volatility","momentum"]
        indicators_analysis={}
        for key,val in state.ptf_indicators_analysis.items():
            if key in req_indicators:
                indicators_analysis[key]=val.model_dump()


        lookback_window=state.manager_state.lookback_window
        current_exit_triggers=state.manager_state.active_triggers.model_dump()


        format_prompt=prompt.format(trade_setup_info=trade_setup_info,position_manager_analysis=position_manager_analysis,current_exit_triggers=current_exit_triggers,current_market_price=current_market_price,indicators_analysis=indicators_analysis,format_instructions=parser.get_format_instructions())
        response=llm.invoke(format_prompt)
        output=parser.parse(response.content)
        state.manager_state.trade_manager_output.risk_decision=output
        return state


    return risk_manager_node
