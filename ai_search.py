"""Búsqueda web de DIOS 3.0 mediante Tavily."""
from __future__ import annotations
import os
import aiohttp

TAVILY_URL = "https://api.tavily.com/search"

async def web_search(query: str, max_results: int = 5) -> list[dict]:
    key = os.getenv("TAVILY_API_KEY")
    if not key:
        return []
    timeout = aiohttp.ClientTimeout(total=18)
    payload = {
        "api_key": key,
        "query": query[:400],
        "search_depth": "basic",
        "max_results": max(1, min(max_results, 5)),
        "include_answer": False,
        "include_raw_content": False,
    }
    async with aiohttp.ClientSession(timeout=timeout) as session:
        async with session.post(TAVILY_URL, json=payload) as response:
            if response.status != 200:
                body = (await response.text())[:300]
                raise RuntimeError(f"Búsqueda web respondió HTTP {response.status}: {body}")
            data = await response.json()
    results = []
    for item in data.get("results", []):
        url = item.get("url", "")
        title = item.get("title", "Sin título")
        content = item.get("content", "")
        if url.startswith(("https://", "http://")) and content:
            results.append({"title": title[:180], "url": url[:700], "content": content[:1800]})
    return results
