from llm.loader import load_llm

from langchain.output_parsers import PydanticOutputParser
from data_fetchers.social_data.interface import AbstractNewsDataFetcher
import inspect
import re

from langgraph.graph import StateGraph, START, END
from langchain_core.messages import ToolMessage


def create_social_data_researcher_workflow(llm_config, news_fetcher: AbstractNewsDataFetcher):
    """
    Creates a Social Data Researcher agent workflow.
    The agent performs deviation reasoning, fetches news if required,
    and synthesizes results into a final decision (Hold/Exit).
    """
    llm = load_llm(llm_config)

    # -------------------------------------------------------
    # 🔹 TOOL METADATA FETCHER
    # -------------------------------------------------------

    @tool
    def fetch_tools_info():
        """Extract documentation-based tool descriptions dynamically."""
        tools = []

        doc = inspect.getdoc(news_fetcher.fetch_news_by_query)
        doc_clean = re.sub(r"\s+", " ", doc or "")
        tools.append({"name": "Fetch News By Query", "description": doc_clean})


        doc = inspect.getdoc(news_fetcher.fetch_news_by_topic)
        doc_clean = re.sub(r"\s+", " ", doc or "")
        tools.append({"name": "Fetch News By Topic", "description": doc_clean})

        return tools

    tools = fetch_tools_info()

    # -------------------------------------------------------
    # 🔹 REACT AGENT NODE
    # -------------------------------------------------------
    def react_agent_node(state: ResearchState):
        print("react agent")
        current_call_count = state.get("current_call_count", 0)
        max_call_count = state.get("max_call_count", 0)
        tech_dev_analysis = state.get("technical_deviation_analysis", "")
        past_memory = state.get("messages", [])
        commodity_info = state.get("commodity_info", "")
        print("past memory:")
        print(past_memory)

        parser = PydanticOutputParser(pydantic_object=ReactOutput)
        prompt = getReactResearchingPrompt()

        format_prompt = prompt.format(
            current_call_count=current_call_count,
            max_call_count=max_call_count,
            tools=tools,
            format_instructions=parser.get_format_instructions(),
            commodity_info=commodity_info,
            technical_deviation_analysis=tech_dev_analysis,
            memory=past_memory
        )

        response = llm.invoke(format_prompt)
        result=parser.parse(response.content)
        print(response.content)
        return {"messages": [result]}

    # -------------------------------------------------------
    # 🔹 CONDITIONAL DECISION NODE
    # -------------------------------------------------------
    def should_continue(state: ResearchState):
        print("should continue")
        memory = state.get("messages", [])
        last_message = memory[-1] if memory else ""
        current_call_count = state.get("current_call_count", 0)
        max_call_count = state.get("max_call_count", 0)

        if(isinstance(last_message,ReactOutput)):
            if(last_message.tool_call is not None):

                if current_call_count < max_call_count:
                    return "tool_call"
                else:
                    return "synthesis"
            else:
                state['final_answer']=last_message.result
                return "stop"
        else:
            raise ValueError("Last message in messages should be react output")

    # -------------------------------------------------------
    # 🔹 TOOL CALLING NODE
    # -------------------------------------------------------
    def tool_calling_node(state: ResearchState):
        print("tool calling")
        memory = state.get("messages", [])
        last_message = memory[-1] if memory else ""



        if isinstance(last_message, ReactOutput):
            tool_call=last_message.tool_call
            args = tool_call.arguments
            if tool_call.tool_name == "Fetch News By Query":
                data = news_fetcher.fetch_news_by_query(
                    query=args.query,
                    past_period_limit=args.past_period_limit
                )
            else:
                data = news_fetcher.fetch_news_by_topic(
                    topic=args.topic,
                    past_period_limit=args.past_period_limit
                )

        
            state["current_call_count"]+=1

            return {"messages": [f"Tool response-content:{data}"]}
        

        return {"messages": ["Tool response-content:Invalid tool call."]}

    # -------------------------------------------------------
    # 🔹 SYNTHESIS NODE
    # -------------------------------------------------------
    def synthesising_node(state: ResearchState):
        print("synthesis node")
        tech_dev_analysis = state.get("technical_deviation_analysis", "")
        past_memory = state.get("messages", [])
        commodity_info = state.get("commodity_info", "")

        parser = PydanticOutputParser(pydantic_object=SocialDeviationAnalysisOutput)
        prompt = get_SynthesisingPrompt()

        format_prompt = prompt.format(
            format_instructions=parser.get_format_instructions(),
            commodity_info=commodity_info,
            technical_deviation_analysis=tech_dev_analysis,
            memory=past_memory
        )

        response = llm.invoke(format_prompt)
        output = parser.parse(response.content)
        setattr(state, "final_answer", output)

    # -------------------------------------------------------
    # 🔹 BUILD WORKFLOW GRAPH
    # -------------------------------------------------------
    workflow = StateGraph(ResearchState)

    workflow.add_node("react_node", react_agent_node)
    workflow.add_node("tool_calling_node", tool_calling_node)
    workflow.add_node("synthesising_node", synthesising_node)

    workflow.add_edge(START, "react_node")

    workflow.add_conditional_edges(
        "react_node",
        should_continue,
        {
            "tool_call": "tool_calling_node",
            "synthesis": "synthesising_node",
            "stop": END,
        },
    )

    workflow.add_edge("tool_calling_node", "react_node")
    workflow.add_edge("synthesising_node", END)

    graph = workflow.compile()
    return graph
