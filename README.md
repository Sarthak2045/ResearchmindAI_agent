# ResearchMind AI

ResearchMind AI is a fully local, autonomous multi-agent research system designed to perform deep web research, synthesize information, and generate structured reports without relying on cloud-based LLM APIs.

The project combines LangGraph's stateful agent orchestration with local LLM inference through Ollama, providing privacy, control, and freedom from API rate limits.

---

## Features

* Multi-agent research workflow
* Fully local LLM inference using Ollama
* Autonomous research planning and execution
* Iterative information gathering and synthesis
* Persistent conversation memory
* Session management and history tracking
* Live web search integration
* Web content extraction and summarization
* Markdown report generation
* Modern dark-mode user interface

---

## Architecture

ResearchMind AI follows an iterative agent workflow:

Planner → Search & Read → Synthesizer → Report Generator

### Planner

* Breaks complex research questions into focused sub-queries.
* Creates a structured research strategy.

### Search & Read

* Uses Tavily Search API to discover relevant sources.
* Scrapes and extracts content using BeautifulSoup.

### Synthesizer

* Evaluates information quality and completeness.
* Determines whether additional research is required.
* Can trigger up to 3 research iterations.

### Report Generator

* Compiles collected insights into a structured markdown report.

---

## Tech Stack

### AI & Agent Framework

* LangGraph
* LangChain
* Ollama
* Llama 3.2

### Backend

* FastAPI
* Uvicorn
* SQLite

### Frontend

* Streamlit
* Custom CSS

### Research Tools

* Tavily Search API
* BeautifulSoup4

---

## System Design

### Local LLM Inference

ResearchMind AI uses Ollama running locally to provide:

* Complete data privacy
* No external LLM API dependency
* No TPM/TPD limitations
* Lower operational costs

### State Management

The system uses a dual-database architecture:

1. LangGraph Checkpointer

   * Stores agent state
   * Maintains conversation memory
   * Supports thread-based interactions

2. SQLite Metadata Database

   * Stores session information
   * Maintains conversation titles
   * Tracks research history

---

## Project Structure

```text
researchmind-ai/
│
├── backend/
│   ├── api/
│   ├── graph/
│   ├── database/
│   └── services/
│
├── frontend/
│   ├── pages/
│   ├── assets/
│   └── styles/
│
├── data/
├── reports/
├── requirements.txt
└── README.md
```

## Installation

### Clone Repository

```bash
git clone https://github.com/yourusername/researchmind-ai.git

cd researchmind-ai
```

### Install Dependencies

```bash
pip install -r requirements.txt
```

### Install Ollama

Download and install Ollama:

https://ollama.com

Pull the Llama model:

```bash
ollama pull llama3.2
```

### Configure Environment

Create a `.env` file:

```env
TAVILY_API_KEY=your_api_key
```

### Start Backend

```bash
uvicorn main:app --reload
```

### Start Frontend

```bash
streamlit run app.py
```

---

## Example Workflow

1. User submits a research query.
2. Planner generates sub-queries.
3. Search agent retrieves sources.
4. Reader extracts web content.
5. Synthesizer evaluates information quality.
6. Additional research is performed if necessary.
7. Final report is generated in markdown format.

---

## Future Improvements

* PDF report export
* Multi-model support
* Citation generation
* Knowledge graph integration
* Local vector database support
* Source credibility scoring
* Research report templates

---

## Why ResearchMind AI?

Most AI research assistants depend heavily on cloud APIs and are constrained by rate limits, costs, and privacy concerns.

ResearchMind AI demonstrates how a powerful research workflow can be built using:

* Local LLMs
* Agentic workflows
* Open-source tooling
* Modern Python frameworks

while maintaining complete ownership of data and infrastructure.

---

## Author

Sarthak Thakur

If you found this project interesting, consider giving the repository a ⭐.
