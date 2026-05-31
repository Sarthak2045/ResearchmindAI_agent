# backend/agent/tools.py
import logging
import httpx
from bs4 import BeautifulSoup
from tavily import TavilyClient
from backend.core.config import settings

logger = logging.getLogger(__name__)

# Initialize Tavily client
tavily_client = TavilyClient(api_key=settings.TAVILY_API_KEY.get_secret_value())

def perform_web_search(query: str, max_results: int = 3) -> list[dict]:
    """
    Searches the web using Tavily API and returns top URLs and snippets.
    """
    logger.info(f"Executing web search for: '{query}'")
    try:
        response = tavily_client.search(query=query, max_results=max_results)
        results = [{"url": res["url"], "content": res["content"]} for res in response.get("results", [])]
        return results
    except Exception as e:
        logger.error(f"Tavily search failed: {e}")
        return []

def scrape_webpage(url: str) -> str:
    """
    Fetches HTML from a URL and extracts the readable text.
    """
    logger.info(f"Scraping content from: {url}")
    try:
        # We use a standard user-agent to prevent basic bot-blocking
        headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
        with httpx.Client(timeout=10.0, headers=headers, follow_redirects=True) as client:
            response = client.get(url)
            response.raise_for_status()
            
            # Parse HTML and extract text, dropping scripts and styles
            soup = BeautifulSoup(response.text, "html.parser")
            for script_or_style in soup(["script", "style", "nav", "footer"]):
                script_or_style.extract()
                
            text = soup.get_text(separator=" ", strip=True)
            # Truncate to avoid context window explosion (approx 4000 chars)
            return text[:1500] 
    except Exception as e:
        logger.error(f"Failed to scrape {url}: {e}")
        return ""