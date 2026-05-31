# backend/agent/graph.py
import logging
import sqlite3
from langgraph.graph import StateGraph, END
from langgraph.checkpoint.sqlite import SqliteSaver
from backend.agent.state import AgentState
from backend.agent.nodes import (
    planner_node,
    search_and_read_node,
    synthesizer_node,
    report_generator_node
)

logger = logging.getLogger(__name__)

def route_after_synthesis(state: AgentState):
    """Conditional routing logic based on the synthesizer's decision."""
    if state.get("needs_more_info", False):
        return "search_and_read"
    return "report_generator"

def compile_agent_graph():
    """Builds and compiles the LangGraph state machine."""
    logger.info("Compiling Agent Graph...")
    
    # 1. Initialize the graph with our custom State schema
    workflow = StateGraph(AgentState)
    
    # 2. Add all our nodes to the graph
    workflow.add_node("planner", planner_node)
    workflow.add_node("search_and_read", search_and_read_node)
    workflow.add_node("synthesizer", synthesizer_node)
    workflow.add_node("report_generator", report_generator_node)
    
    # 3. Define the standard directed edges (the linear path)
    workflow.set_entry_point("planner")
    workflow.add_edge("planner", "search_and_read")
    workflow.add_edge("search_and_read", "synthesizer")
    
    # 4. Define the conditional edge (the cycle logic)
    workflow.add_conditional_edges(
        "synthesizer",           # Node that determines the routing
        route_after_synthesis,   # The function containing the logic
        {
            "search_and_read": "search_and_read",     # If logic returns "search_and_read", go there
            "report_generator": "report_generator"    # If logic returns "report_generator", go there
        }
    )
    
    # 5. Finish the graph
    workflow.add_edge("report_generator", END)
    
    # 6. Attach SQLite Checkpointer for persistent memory across API calls
    # check_same_thread=False prevents FastAPI threading errors
    conn = sqlite3.connect("research_memory.db", check_same_thread=False)
    memory = SqliteSaver(conn)
    
    # Compile the graph into a runnable application
    app = workflow.compile(checkpointer=memory)
    return app

# Expose a compiled instance to be imported by the FastAPI backend
agent_app = compile_agent_graph()

def run_agent(query: str, thread_id: str) -> dict:
    """
    Main runner function to execute the agent.
    thread_id ensures we can track separate user sessions in the SQLite memory.
    """
    # The config dictionary passes the thread_id to the checkpointer
    config = {"configurable": {"thread_id": thread_id}}
    
    # The initial input to kick off the graph
    initial_state = {
        "user_query": query,
        "search_queries": [],
        "urls_visited": [],
        "research_data": [],
        "iteration_count": 0,
        "needs_more_info": False
    }
    
    # .invoke runs the graph from start to END, returning the final state
    final_state = agent_app.invoke(initial_state, config=config)
    
    return {
        "report": final_state.get("final_report", "No report generated."),
        "sources": final_state.get("urls_visited", [])
    }