"""Outil de recherche sémantique (RAG) dans les documents PDF internes."""

from pathlib import Path
from langchain_chroma import Chroma
from langchain_core.tools import tool

from app.config import get_embeddings, get_settings
from app.rag.ingest_pdf import COLLECTION_NAME


@tool
def search_company_documents(query: str) -> str:
    """Recherche des informations dans les documents internes PDF de l'entreprise
    (politique SAV et retours, délais et surcoûts logistiques par État brésilien,
    grille des commissions par catégorie et conditions de paiement)."""
    settings = get_settings()
    persist_dir = Path(getattr(settings, "chroma_persist_dir", "chroma_db"))

    if not persist_dir.exists():
        return (
            "La base documentaire ChromaDB n'est pas encore initialisée. "
            "Exécute d'abord 'uv run python -m app.rag.ingest_pdf'."
        )

    vectorstore = Chroma(
        collection_name=COLLECTION_NAME,
        embedding_function=get_embeddings(),
        persist_directory=str(persist_dir),
    )

    results = vectorstore.similarity_search(query, k=4)
    if not results:
        return "Aucun passage pertinent trouvé dans les documents internes."

    formatted_chunks = []
    for idx, doc in enumerate(results, start=1):
        source = doc.metadata.get("source_file", "Document inconnu")
        page = doc.metadata.get("page", 0) + 1
        formatted_chunks.append(
            f"[Extrait {idx} | Source : {source}, Page {page}]\n{doc.page_content.strip()}"
        )

    return "\n\n---\n\n".join(formatted_chunks)