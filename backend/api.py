# backend/api.py
import logging
import uuid
import sqlite3
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import List, Dict, Optional

from backend.agent.graph import run_agent

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="ResearchMind AI API",
    description="Autonomous multi-step research agent backend",
    version="1.1.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], 
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- DATABASE SETUP ---
def init_db():
    """Creates a metadata table to store session titles alongside LangGraph checkpoints."""
    conn = sqlite3.connect("research_memory.db")
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS session_metadata (
            thread_id TEXT PRIMARY KEY,
            title TEXT
        )
    ''')
    conn.commit()
    conn.close()

init_db()

# --- PYDANTIC SCHEMAS ---
class ResearchRequest(BaseModel):
    query: str = Field(..., description="The main research topic or question.")

class FollowUpRequest(BaseModel):
    thread_id: str = Field(..., description="The unique ID of the prior research session.")
    query: str = Field(..., description="The follow-up question.")

class ResearchResponse(BaseModel):
    thread_id: str
    report: str
    sources: List[str]

# --- ENDPOINTS ---
@app.post("/research", response_model=ResearchResponse)
async def start_research(request: ResearchRequest):
    try:
        thread_id = str(uuid.uuid4())
        logger.info(f"Starting new research session: {thread_id}")
        
        # Save the title (first 35 chars of the query)
        title = request.query[:35] + ("..." if len(request.query) > 35 else "")
        conn = sqlite3.connect("research_memory.db")
        cursor = conn.cursor()
        cursor.execute("INSERT OR IGNORE INTO session_metadata (thread_id, title) VALUES (?, ?)", (thread_id, title))
        conn.commit()
        conn.close()
        
        result = run_agent(query=request.query, thread_id=thread_id)
        
        return ResearchResponse(
            thread_id=thread_id,
            report=result["report"],
            sources=result["sources"]
        )
    except Exception as e:
        logger.error(f"Error in research endpoint: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/followup", response_model=ResearchResponse)
async def followup_research(request: FollowUpRequest):
    try:
        logger.info(f"Continuing research session: {request.thread_id}")
        result = run_agent(query=request.query, thread_id=request.thread_id)
        return ResearchResponse(
            thread_id=request.thread_id,
            report=result["report"],
            sources=result["sources"]
        )
    except Exception as e:
        logger.error(f"Error in followup endpoint: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/history")
async def get_history():
    try:
        conn = sqlite3.connect("research_memory.db")
        cursor = conn.cursor()
        
        # Join LangGraph's checkpoint table with our custom metadata table
        cursor.execute("""
            SELECT DISTINCT c.thread_id, m.title 
            FROM checkpoints c 
            LEFT JOIN session_metadata m ON c.thread_id = m.thread_id
        """)
        rows = cursor.fetchall()
        conn.close()
        
        # Format for the frontend
        sessions = [{"thread_id": row[0], "title": row[1] or f"Session {row[0][:8]}"} for row in rows]
        return {"past_sessions": sessions[::-1]} # Return reversed so newest is at the top
        
    except sqlite3.OperationalError:
        return {"past_sessions": []}
    except Exception as e:
        logger.error(f"Error fetching history: {e}")
        raise HTTPException(status_code=500, detail="Failed to fetch history")

@app.delete("/session/{thread_id}")
async def delete_session(thread_id: str):
    """Deletes a session's memory and metadata."""
    try:
        conn = sqlite3.connect("research_memory.db")
        cursor = conn.cursor()
        cursor.execute("DELETE FROM checkpoints WHERE thread_id = ?", (thread_id,))
        cursor.execute("DELETE FROM session_metadata WHERE thread_id = ?", (thread_id,))
        conn.commit()
        conn.close()
        logger.info(f"Deleted session: {thread_id}")
        return {"status": "success"}
    except Exception as e:
        logger.error(f"Error deleting session: {e}")
        raise HTTPException(status_code=500, detail="Failed to delete session")