"""Point d'entrée principal de l'application FastAPI."""

from pathlib import Path
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.api.routes import router

Path("static/charts").mkdir(parents=True, exist_ok=True)

app = FastAPI(
    title="AI E-Commerce Analytics Assistant",
    description="Assistant analytique hybride (Text-to-SQL PostgreSQL + RAG PDF + Recherche Web).",
    version="1.0.0",
)

app.mount("/static", StaticFiles(directory="static"), name="static")
app.include_router(router)