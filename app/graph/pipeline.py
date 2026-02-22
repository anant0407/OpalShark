from langgraph.graph import StateGraph, END
from app.graph.state import GraphState
from app.agents.drafter import drafter_node
from app.agents.challenger import challenger_node
from app.agents.judge import judge_node


def build_pipeline():
    graph = StateGraph(GraphState)

    graph.add_node("drafter", drafter_node)
    graph.add_node("challenger", challenger_node)
    graph.add_node("judge", judge_node)

    graph.set_entry_point("drafter")
    graph.add_edge("drafter", "challenger")
    graph.add_edge("challenger", "judge")
    graph.add_edge("judge", END)

    return graph.compile()


pipeline = build_pipeline()
