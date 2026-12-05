"""Routes HTTP de l'API FastAPI."""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.agent.graph import ask_agent

router = APIRouter()


class ChatRequest(BaseModel):
    """Modèle de validation d'une question envoyée par le client."""

    question: str = Field(
        ...,
        min_length=2,
        description="Question métier en langage naturel.",
        examples=["Quelles sont les 5 meilleures catégories par chiffre d'affaires ?"],
    )
    thread_id: str = Field(
        default="default",
        description="Identifiant de session pour conserver la mémoire de conversation.",
    )


class ChatResponse(BaseModel):
    """Modèle de réponse structurée renvoyée au client."""

    answer: str
    chart_path: str | None = None
    thread_id: str


@router.get("/health", tags=["Système"])
def health_check() -> dict[str, str]:
    """Vérifie que le serveur API est opérationnel."""
    return {"status": "ok"}


@router.post("/chat", response_model=ChatResponse, tags=["Assistant"])
def chat_endpoint(payload: ChatRequest) -> ChatResponse:
    """Transmet la question à l'agent LangGraph et renvoie sa réponse."""
    try:
        result = ask_agent(question=payload.question, thread_id=payload.thread_id)
        return ChatResponse(
            answer=result["answer"] or "",
            chart_path=result.get("chart_path"),
            thread_id=payload.thread_id,
        )
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Erreur lors du traitement de la requête par l'agent : {exc}",
        ) from exc