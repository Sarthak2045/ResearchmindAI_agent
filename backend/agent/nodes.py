# backend/agent/nodes.py
import logging
import json
import time
from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI
from langchain_groq import ChatGroq
from langchain_community.llms import Ollama  
from backend.core.config import settings
from backend.agent.state import AgentState
from backend.agent.tools import perform_web_search, scrape_webpage

logger = logging.getLogger(__name__)

# --- LLM INITIALIZATION ---
def get_llm():
    provider = settings.LLM_PROVIDER.lower()
    
    if provider == "ollama":
        logger.info("Initializing Local Ollama Instance (Llama 3.2)...")
        # Connects to your local running Ollama desktop application
        return Ollama(
            base_url="http://localhost:11434",
            model="llama3.2",
            temperature=0.2
        )
    elif provider == "groq":
        return ChatGroq(
            api_key=settings.GROQ_API_KEY.get_secret_value(),
            model_name="llama-3.1-8b-instant",
            temperature=0.2
        )
    else:
        return ChatOpenAI(
            api_key=settings.OPENAI_API_KEY.get_secret_value(),
            model="gpt-4o",
            temperature=0.2
        )

llm = get_llm()

# --- NODES ---

def planner_node(state: AgentState) -> dict:
    """Breaks down the user query into specific search queries."""
    logger.info("--- NODE: PLANNER ---")
    
    prompt = ChatPromptTemplate.from_messages([
        ("system", "You are an expert research strategist. Break down the user's topic into 2 specific, highly targeted search queries. Return ONLY a JSON array of strings. Example: [\"query 1\", \"query 2\"]"),
        ("human", "Topic: {topic}")
    ])
    
    chain = prompt | llm
    response = chain.invoke({"topic": state["user_query"]})
    
    try:
        # Local models sometimes append conversational fluff. 
        # We find the bounds of the JSON array safely.
        content = response if isinstance(response, str) else response.content
        start = content.find("[")
        end = content.rfind("]") + 1
        json_str = content[start:end].strip()
        search_queries = json.loads(json_str)
    except (json.JSONDecodeError, ValueError):
        logger.error("Failed to parse planner output. Defaulting to exact query.")
        search_queries = [state["user_query"]]
        
    return {"search_queries": search_queries, "iteration_count": state.get("iteration_count", 0) + 1}


def search_and_read_node(state: AgentState) -> dict:
    """Executes searches and scrapes content."""
    logger.info("--- NODE: SEARCH & READ ---")
    queries = state["search_queries"]
    visited = state.get("urls_visited", [])
    new_research = []
    new_urls = []
    
    for query in queries:
        time.sleep(1) # Mild buffer for network stability
        search_results = perform_web_search(query, max_results=2)
        for result in search_results:
            url = result["url"]
            if url not in visited:
                logger.info(f"Reading new source: {url}")
                page_text = scrape_webpage(url)
                if page_text:
                    formatted_data = f"Source: {url}\nContent: {page_text}\n"
                    new_research.append(formatted_data)
                    new_urls.append(url)
                    
    return {
        "urls_visited": visited + new_urls,
        "research_data": new_research
    }


def synthesizer_node(state: AgentState) -> dict:
    """Evaluates if the gathered data is sufficient to answer the user's query."""
    logger.info("--- NODE: SYNTHESIZER ---")
    
    # Get the current iteration count (default to 0)
    current_iterations = state.get("iteration_count", 0)
    
    # Prevent infinite loops - hard stop after 2 loops
    if current_iterations >= 2:
        logger.info("Max iterations reached. Forcing report generation.")
        return {"needs_more_info": False, "iteration_count": current_iterations + 1}
        
    all_data = "\n\n".join(state["research_data"])
    
    prompt = ChatPromptTemplate.from_messages([
        ("system", "You are a research evaluator. Look at the gathered data. Does it contain enough detailed, factual information to comprehensively answer the user's query? Answer strictly with 'YES' or 'NO'."),
        ("human", "User Query: {query}\n\nGathered Data: {data}")
    ])
    
    chain = prompt | llm
    response = chain.invoke({"query": state["user_query"], "data": all_data})
    content = response if isinstance(response, str) else response.content
    
    needs_more = "NO" in content.upper()
    logger.info(f"Needs more info? {needs_more}")
    
    if needs_more:
        # Increment counter and trigger the loop back to search
        return {
            "needs_more_info": True, 
            "search_queries": [state["user_query"] + " latest updates"],
            "iteration_count": current_iterations + 1
        }
    
    # Increment counter and proceed to report generation
    return {"needs_more_info": False, "iteration_count": current_iterations + 1}


def report_generator_node(state: AgentState) -> dict:
    """Formats the final report using the compiled research."""
    logger.info("--- NODE: REPORT GENERATOR ---")
    all_data = "\n\n".join(state["research_data"])
    
    prompt = ChatPromptTemplate.from_messages([
        ("system", "You are an expert technical writer. Write a comprehensive, well-structured markdown report answering the user's query using ONLY the provided data. You must include inline citations using the source URLs provided in the data. Make it look professional."),
        ("human", "User Query: {query}\n\nResearch Data:\n{data}")
    ])
    
    chain = prompt | llm
    response = chain.invoke({"query": state["user_query"], "data": all_data})
    content = response if isinstance(response, str) else response.content
    
    return {"final_report": content}