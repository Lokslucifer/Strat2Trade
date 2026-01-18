from models.llm_state import StrategyIdentificationContext,IdentificationAgentOutput,BaseAgentState
from typing import Optional


class AgentWorflows:
    def __init__(self):
        self.strategy_identifier_wf=None
        self.dr_agent_wf=None
        self.entry_agent_wf=None
        self.management_agent_wf=None

    def execute_strategy_identifier(self,context:StrategyIdentificationContext)->Optional[IdentificationAgentOutput]:
        state=BaseAgentState(context=context)
        output=self.strategy_identifier_wf.invoke(state)
        validated_state=BaseAgentState.model_validate(output)
        result=validated_state.output
        if not isinstance(result,IdentificationAgentOutput):
            raise ValueError()
        
        return result
