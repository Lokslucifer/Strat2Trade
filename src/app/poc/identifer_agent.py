from poc.agent_schema import IdentificationAgentState, StrategyIdentification, ExitTrigger
from poc.strategy import Strategy
from langchain.output_parsers import PydanticOutputParser
from typing import List, Optional
from langgraph.graph import StateGraph, START, END

from llm_client import LLMClient
from poc.prompts.identification_agent import (
    get_strategy_identifying_prompt,
    get_exit_trigger_setup_prompt
)


def create_strategy_identifier_node(llm: LLMClient):

    def strategy_identifier_node(state: IdentificationAgentState):
        parser = PydanticOutputParser(pydantic_object=StrategyIdentification)
        prompt = get_strategy_identifying_prompt()
        context = state.context

        formatted_prompt = prompt.format(
            features=context.features,
            strategies=context.strategies,
            current_price=context.current_price,
            format_instructions=parser.get_format_instructions()
        )

        def validate_strategy_identification_output(
            output: StrategyIdentification,
            strategies: List[Strategy]
        ):
            # None is allowed → means "no valid strategy"
            if output.strategy_id is None:
                return

            valid_ids = {strategy.id for strategy in strategies}
            if output.strategy_id not in valid_ids:
                raise ValueError(f"Invalid strategy_id: {output.strategy_id}")

        result = llm.invoke(
            context=formatted_prompt,
            syntax_validator=parser,
            semantic_validator=validate_strategy_identification_output,
            semantic_validator_args={"strategies": context.strategies}
        )

        state.strategy_analysis = result
        return state

    return strategy_identifier_node


def create_exit_trigger_setup_node(llm: LLMClient):

    def exit_trigger_setup_node(state: IdentificationAgentState):
        parser = PydanticOutputParser(pydantic_object=ExitTrigger)
        prompt = get_exit_trigger_setup_prompt()
        context = state.context
        strategy_analysis = state.strategy_analysis

        # 🚨 Guard: no strategy selected → no exit trigger
        if strategy_analysis.strategy_id is None:
            state.exit_trigger = None
            return state

        cur_strategy: Optional[Strategy] = next(
            (s for s in context.strategies if s.id == strategy_analysis.strategy_id),
            None
        )

        if cur_strategy is None:
            raise ValueError("Selected strategy not found in strategy list")

        formatted_prompt = prompt.format(
            features=context.features,
            strategy=cur_strategy,
            current_price=context.current_price,
            format_instructions=parser.get_format_instructions()
        )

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

        state.exit_trigger = result
        return state

    return exit_trigger_setup_node

def trigger_router_node(state: IdentificationAgentState):
    if state.strategy_analysis.strategy_id is None:
        return "end"
    return "continue"


def create_identifier_agent(llm_config):

    llm = LLMClient(**llm_config)
    workflow = StateGraph(IdentificationAgentState)

    identifier_node = create_strategy_identifier_node(llm)
    trigger_setup_node = create_exit_trigger_setup_node(llm)

    # Nodes
    workflow.add_node("STRATEGY_IDENTIFIER_NODE", identifier_node)
    workflow.add_node("EXIT_TRIGGER_SETUP_NODE", trigger_setup_node)

    # Edges
    workflow.add_edge(START, "STRATEGY_IDENTIFIER_NODE")

    # ✅ CONDITIONAL ROUTING
    workflow.add_conditional_edges(
        "STRATEGY_IDENTIFIER_NODE",
        trigger_router_node,
        {
            "continue": "EXIT_TRIGGER_SETUP_NODE",
            "end": END
        }
    )

    workflow.add_edge("EXIT_TRIGGER_SETUP_NODE", END)

    # Compile graph
    graph = workflow.compile()
    return graph