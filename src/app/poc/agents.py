from poc.agent_schema import *
from poc.identifer_agent import create_identifier_agent
from poc.manager_agent import create_manager_agent

llm_config = {
    "model_name": "openai/gpt-oss-120b",
    "provider": "groq"
}

identifier_agent = create_identifier_agent(llm_config)
manager_agent = create_manager_agent(llm_config)


def run_identifier_agent(
    context: IdentificationContext
) -> IdentificationAgentOutput:

    input_state = IdentificationAgentState(context=context)
    output_state_dict = identifier_agent.invoke(input_state)

    output_state = IdentificationAgentState.parse_obj(output_state_dict)

    strategy_analysis = output_state.strategy_analysis
    exit_trigger = output_state.exit_trigger
    
    if exit_trigger is None:
        stop_loss=None
        take_profit=None
    else:
        stop_loss=exit_trigger.stop_loss
        take_profit=exit_trigger.take_profit

    return IdentificationAgentOutput(
        strategy_id=strategy_analysis.strategy_id,
        confidence_score=strategy_analysis.confidence_score,
        stop_loss=stop_loss,
        take_profit=take_profit,
        reasoning=(
            f"{strategy_analysis.model_dump()},"
            f"{None if exit_trigger is None else exit_trigger.model_dump()}"
        )
    )


def run_manager_agent(
    context: ManagementContext
) -> ManagementAgentOutput:

    input_state = ManagementAgentState(context=context)
    output_state_dict = manager_agent.invoke(input_state)  # ✅ FIXED

    output_state = ManagementAgentState.parse_obj(output_state_dict)

    strategy_status = output_state.strategy_status
    exit_trigger = output_state.exit_trigger

    if exit_trigger is None:
        stop_loss=None
        take_profit=None
    else:
        stop_loss=exit_trigger.stop_loss
        take_profit=exit_trigger.take_profit


    return ManagementAgentOutput(
        is_intact=strategy_status.is_intact,
        stop_loss=stop_loss,
        take_profit=take_profit,
        reasoning=(
            f"{strategy_status.model_dump()},"
            f"{None if exit_trigger is None else exit_trigger.model_dump()}"
        )
    )
