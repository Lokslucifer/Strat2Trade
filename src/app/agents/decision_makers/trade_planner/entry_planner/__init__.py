from llm.loader import load_llm
from agents.decision_makers.trade_planner.entry_planner.prompt import get_entry_planning_prompt
from langchain.output_parsers import PydanticOutputParser
from models.agent.state.agent_output import TradePlannerOutput
from models.agent.state.agent_state import AgentState,PlannerState
from models.agent.state.agent_output import TradeEntryDecisionOutput,TradePlannerOutput


def create_entry_planner_node(llm_config):
    llm = load_llm(llm_config)
    
    def entry_planner_node(state:AgentState):
        parser = PydanticOutputParser(pydantic_object=TradeEntryDecisionOutput)
        trend_structure_analysis={"Higher Time Frame(1 Week)":state.htf_pattern_analysis['trend_structure'].model_dump(),"Primary Time Frame(1 Day)":state.ptf_pattern_analysis['trend_structure'].model_dump()}
        indicators_analysis={}
        for key,val in state.ptf_indicators_analysis.items():
            indicators_analysis[key]=val.model_dump()
        
        prompt=get_entry_planning_prompt()
        format_prompt=prompt.format(trend_structure_analysis=trend_structure_analysis,indicators_analysis=indicators_analysis,format_instructions=parser.get_format_instructions(),)
        response=llm.invoke(format_prompt)
        output=parser.parse(response.content)
        trade_planner_output=TradePlannerOutput(trade_decision=output)
        trade_planner_state=PlannerState(trade_planner_output=trade_planner_output)
        state.planner_state=trade_planner_state
        return state

    return entry_planner_node
