from llm.loader import load_llm
from agents.decision_makers.exit_specialist.prompt import get_exit_decision_making_prompt
from langchain.output_parsers import PydanticOutputParser
from models.agent.state.agent_output import EntryExitDecisionOutput
from models.agent.state.agent_state import AgentState



def create_exit_specialist_node(llm_config):
    llm = load_llm(llm_config)


    def exit_specialist_node(state:AgentState):
        parser = PydanticOutputParser(pydantic_object=EntryExitDecisionOutput)
        prompt=get_exit_decision_making_prompt()

        candle_structure_analysis=state.ltf_pattern_analysis['candle_structure'].model_dump()
        indicators_analysis={}
        req_indicators=["volatility","momentum"]
        for key,val in state.ptf_indicators_analysis.items():
            if key in req_indicators:
                indicators_analysis[key]=val.model_dump()
        
        format_prompt=prompt.format(candle_structure_analysis=candle_structure_analysis,indicators_analysis=indicators_analysis,format_instructions=parser.get_format_instructions())
        response=llm.invoke(format_prompt)
        output=parser.parse(response.content)
        state.exit_decision=output
        return state


    return exit_specialist_node
