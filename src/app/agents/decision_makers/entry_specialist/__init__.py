from llm.loader import load_llm
from agents.decision_makers.entry_specialist.prompt import get_entry_decision_making_prompt
from langchain.output_parsers import PydanticOutputParser
from models.agent.state.agent_output import EntryExitDecisionOutput
from models.agent.state.agent_state import AgentState



def create_entry_specialist_node(llm_config):
    llm = load_llm(llm_config)


    def entry_specialist_node(state:AgentState):
        parser = PydanticOutputParser(pydantic_object=EntryExitDecisionOutput)
        prompt=get_entry_decision_making_prompt()

        candle_structure_analysis=state.ltf_pattern_analysis['candle_structure'].model_dump()
        indicators_analysis={}
        req_indicators=["volatility","momentum"]
        for key,val in state.ptf_indicators_analysis.items():
            if key in req_indicators:
                indicators_analysis[key]=val.model_dump()
        
        format_prompt=prompt.format(candle_structure_analysis=candle_structure_analysis,indicators_analysis=indicators_analysis,format_instructions=parser.get_format_instructions())
        response=llm.invoke(format_prompt)
        output=parser.parse(response.content)
        state.entry_decision=output
        return state


    return entry_specialist_node
