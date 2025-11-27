import os
import requests
from typing import List, Dict
from agentops_supervisor.config import config
from agentops_supervisor.observability.logger import StructuredLogger

logger = StructuredLogger("SerpAPI")

SERPAPI_KEY = os.getenv("SERPAPI_KEY")

def search_products(query: str, num_results: int = 3) -> List[Dict]:
    """
    Use SerpAPI to search for product listings matching query.
    Returns list of products with title, link, price, snippet.
    """
    logger.info(f"Searching products for query: {query}")
    url = "https://serpapi.com/search.json"
    params = {
        "engine": "google",
        "q": query,
        "tbm": "shop",
        "hl": "en",
        "gl": "in",
        "api_key": SERPAPI_KEY,
        "num": num_results
    }
    resp = requests.get(url, params=params)
    resp.raise_for_status()
    data = resp.json()
    results = []
    for item in data.get("shopping_results", []):
        results.append({
            "title": item.get("title"),
            "link": item.get("link"),
            "price": item.get("price"),
            "snippet": item.get("snippet")
        })
    return results
