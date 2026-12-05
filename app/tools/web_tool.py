"""Outil de recherche web externe via l'API Tavily."""

from tavily import TavilyClient
from langchain_core.tools import tool

from app.config import get_settings


@tool
def search_web(query: str) -> str:
    """Effectue une recherche sur Internet pour obtenir des informations externes
    ou d'actualité absentes de la base de données et des documents internes
    (ex: taux de change BRL/EUR, réglementation e-commerce, contexte marché)."""
    settings = get_settings()
    api_key = getattr(settings, "tavily_api_key", None)

    if not api_key:
        return "Clé API Tavily manquante dans le fichier .env (TAVILY_API_KEY)."

    try:
        client = TavilyClient(api_key=api_key)
        response = client.search(query=query, max_results=3, search_depth="basic")
        results = response.get("results", [])

        if not results:
            return "Aucun résultat pertinent trouvé sur le web."

        formatted = []
        for idx, item in enumerate(results, start=1):
            title = item.get("title", "Sans titre")
            url = item.get("url", "")
            content = item.get("content", "").strip()
            formatted.append(f"[Résultat {idx} | {title}]\nSource : {url}\n{content}")

        return "\n\n---\n\n".join(formatted)

    except Exception as exc:
        return f"Erreur lors de la recherche web Tavily : {exc}"