# frontend/app.py
import os
import streamlit as st
import requests

API_BASE_URL = os.getenv("API_BASE_URL", "http://127.0.0.1:8000")

st.set_page_config(page_title="ResearchMind AI", page_icon="🧠", layout="wide", initial_sidebar_state="expanded")

st.markdown("""
<style>
    html, body, [class*="css"]  { font-family: "Didot", "Times New Roman", serif !important; font-weight: 300; letter-spacing: 0.5px; }
    .stChatInputContainer { border: 1px solid #333333 !important; border-radius: 0px !important; background-color: #000000 !important; }
    .stChatMessage { background-color: transparent !important; border-bottom: 1px solid #111111; padding-bottom: 2rem; padding-top: 1rem; }
    hr { border-color: #222222 !important; }
    .stButton>button { border: 1px solid #444444 !important; border-radius: 0px !important; background-color: transparent !important; color: #ffffff !important; transition: all 0.3s ease; }
    .stButton>button:hover { border: 1px solid #ffffff !important; background-color: #ffffff !important; color: #000000 !important; }
    
    /* Specific styling to make the delete button look clean */
    .delete-btn .stButton>button { border-color: #331111 !important; color: #ff5555 !important; }
    .delete-btn .stButton>button:hover { background-color: #ff5555 !important; color: #ffffff !important; }
</style>
""", unsafe_allow_html=True)

if "thread_id" not in st.session_state:
    st.session_state.thread_id = None
if "messages" not in st.session_state:
    st.session_state.messages = []

def fetch_history():
    try:
        response = requests.get(f"{API_BASE_URL}/history")
        if response.status_code == 200:
            return response.json().get("past_sessions", [])
    except requests.exceptions.ConnectionError:
        st.sidebar.error("Backend API offline.")
    return []

def delete_session(thread_id):
    try:
        requests.delete(f"{API_BASE_URL}/session/{thread_id}")
        if st.session_state.thread_id == thread_id:
            st.session_state.thread_id = None
            st.session_state.messages = []
    except Exception as e:
        st.sidebar.error(f"Failed to delete: {e}")

with st.sidebar:
    st.markdown("<h2 style='font-weight: 400; letter-spacing: 2px;'>RESEARCHMIND</h2>", unsafe_allow_html=True)
    st.markdown("<p style='color: #888888; font-size: 0.9em;'>Autonomous Data Synthesis</p>", unsafe_allow_html=True)
    st.write("")
    
    if st.button("NEW SESSION", use_container_width=True):
        st.session_state.thread_id = None
        st.session_state.messages = []
        st.rerun()
        
    st.divider()
    st.markdown("<p style='color: #666666; font-size: 0.8em; text-transform: uppercase;'>Session Archives</p>", unsafe_allow_html=True)
    
    sessions = fetch_history()
    if sessions:
        for session in sessions:
            col1, col2 = st.columns([0.85, 0.15])
            with col1:
                if st.button(session["title"], key=f"sel_{session['thread_id']}", use_container_width=True):
                    st.session_state.thread_id = session['thread_id']
                    st.session_state.messages = [{"role": "assistant", "content": f"Reconnected to memory bank: `{session['title']}`. Awaiting follow-up."}]
                    st.rerun()
            with col2:
                # Wrap the delete button in a specific container to apply the red CSS styling
                with st.container():
                    st.markdown('<div class="delete-btn">', unsafe_allow_html=True)
                    if st.button("✕", key=f"del_{session['thread_id']}", use_container_width=True):
                        delete_session(session['thread_id'])
                        st.rerun()
                    st.markdown('</div>', unsafe_allow_html=True)
    else:
        st.markdown("<p style='color: #444444; font-size: 0.8em;'>No prior records.</p>", unsafe_allow_html=True)

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

if prompt := st.chat_input("Enter research parameter..."):
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        with st.spinner("Synthesizing data (Local models may take 1-2 minutes)..."):
            try:
                if st.session_state.thread_id is None:
                    response = requests.post(f"{API_BASE_URL}/research", json={"query": prompt})
                else:
                    response = requests.post(f"{API_BASE_URL}/followup", json={"thread_id": st.session_state.thread_id, "query": prompt})
                
                if response.status_code == 200:
                    data = response.json()
                    st.session_state.thread_id = data["thread_id"]
                    report = data["report"]
                    sources = data.get("sources", [])
                    
                    full_response = f"{report}\n\n---\n**VERIFIED SOURCES:**\n"
                    for source in sources:
                        full_response += f"[{source}]({source})\n"
                        
                    st.markdown(full_response)
                    st.session_state.messages.append({"role": "assistant", "content": full_response})
                    st.rerun()
                    
                else:
                    error_msg = f"Error: {response.text}"
                    st.error(error_msg)
                    st.session_state.messages.append({"role": "assistant", "content": error_msg})
                    
            except Exception as e:
                st.error(f"Connection failure: {e}")