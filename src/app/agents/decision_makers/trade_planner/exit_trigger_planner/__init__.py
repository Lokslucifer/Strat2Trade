from llm.loader import load_llm
from agents.decision_makers.trade_planner.exit_trigger_planner.prompt import get_exit_trigger_planning_prompt
from langchain.output_parsers import PydanticOutputParser
from models.agent.state.agent_output import ExitTriggerSetUp
from models.agent.state.agent_state import AgentState,PlannerState


def create_exit_trigger_planner_node(llm_config):
    llm = load_llm(llm_config)
    
    def exit_trigger_planner_node(state:AgentState):
        parser = PydanticOutputParser(pydantic_object=ExitTriggerSetUp)
        indicators_analysis={}
        req_indicators=["volatility","momentum"]
        for key,val in state.ptf_indicators_analysis.items():
            if key in req_indicators:
                indicators_analysis[key]=val.model_dump()

        trade_setup_info=state.planner_state.trade_planner_output.trade_decision.trade_setup.model_dump()
        current_market_price=state.real_time_price
        
        prompt=get_exit_trigger_planning_prompt()
        format_prompt=prompt.format(indicators_analysis=indicators_analysis,trade_setup_info=trade_setup_info,current_market_price=current_market_price,format_instructions=parser.get_format_instructions(),)
        response=llm.invoke(format_prompt)
        output=parser.parse(response.content)
        state.planner_state.trade_planner_output.risk_decision=output
        return state

    return exit_trigger_planner_node
