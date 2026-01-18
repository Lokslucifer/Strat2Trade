from poc.agent_schema import (
    ManagementAgentState,
    StrategyIntegrityStatus,
    ExitTrigger
)
from langchain.output_parsers import PydanticOutputParser
from typing import Optional
from langgraph.graph import StateGraph, START, END

from llm_client import LLMClient
from poc.prompts.mangement_agent import (
    get_strategy_intact_checking_prompt,
    get_exit_trigger_manage_prompt
)


def create_strategy_intact_checker_node(llm: LLMClient):

    def strategy_intact_checker_node(state: ManagementAgentState):
        parser = PydanticOutputParser(pydantic_object=StrategyIntegrityStatus)
        prompt = get_strategy_intact_checking_prompt()
        context = state.context

        formatted_prompt = prompt.format(
            entry_price=context.entry_price,
            current_price=context.current_price,
            bars_held=context.bars_held,
            unrealized_pnl=context.unrealized_pnl,
            features=context.features,
            strategy=context.strategy,
            format_instructions=parser.get_format_instructions()
        )
        print("Strategy intact checker")
        print(formatted_prompt)

        result = llm.invoke(
            context=formatted_prompt,
            syntax_validator=parser
        )

        print("strategy status result")
        print(result)
        
        state.strategy_status = result
        return state

    return strategy_intact_checker_node


def create_exit_trigger_manage_node(llm: LLMClient):

    def exit_trigger_manage_node(state: ManagementAgentState):
        parser = PydanticOutputParser(pydantic_object=ExitTrigger)
        prompt = get_exit_trigger_manage_prompt()
        context = state.context

        # 🚨 Guard: strategy must exist
        if context.strategy is None:
            state.exit_trigger = None
            return state

        formatted_prompt = prompt.format(
            entry_price=context.entry_price,
            current_price=context.current_price,
            bars_held=context.bars_held,
            unrealized_pnl=context.unrealized_pnl,
            features=context.features,
            strategy=context.strategy,
            stop_loss=context.stop_loss,
            take_profit=context.take_profit,
            format_instructions=parser.get_format_instructions()
        )
        print("Exit Trigger Manager")
        print(formatted_prompt)

        def validate_exit_trigger_output(
            output: ExitTrigger,
            current_price: float
        ):
            # Assumes LONG trades
            if output.stop_loss >= current_price:
                raise ValueError("Stop-loss must be below current price")

            if output.take_profit <= current_price:
                raise ValueError("Take-profit must be above current price")

        result = llm.invoke(
            context=formatted_prompt,
            syntax_validator=parser,
            semantic_validator=validate_exit_trigger_output,
            semantic_validator_args={"current_price": context.current_price}
        )
        print("exit result")
        print(result)

        state.exit_trigger = result
        return state

    return exit_trigger_manage_node


def trigger_router_node(state: ManagementAgentState):
    # Defensive: strategy_status may be missing if LLM failed
    if not state.strategy_status or not state.strategy_status.is_intact:
        return "end"
    return "continue"


def create_manager_agent(llm_config):

    llm = LLMClient(**llm_config)
    workflow = StateGraph(ManagementAgentState)

    strategy_intact_checker = create_strategy_intact_checker_node(llm)
    trigger_manage_node = create_exit_trigger_manage_node(llm)

    # Nodes
    workflow.add_node(
        "STRATEGY_INTACT_CHECKER_NODE",
        strategy_intact_checker
    )
    workflow.add_node(
        "EXIT_TRIGGER_MANAGE_NODE",
        trigger_manage_node
    )

    # Edges
    workflow.add_edge(START, "STRATEGY_INTACT_CHECKER_NODE")

    workflow.add_conditional_edges(
        "STRATEGY_INTACT_CHECKER_NODE",
        trigger_router_node,
        {
            "continue": "EXIT_TRIGGER_MANAGE_NODE",
            "end": END
        }
    )

    workflow.add_edge("EXIT_TRIGGER_MANAGE_NODE", END)

    return workflow.compile()
