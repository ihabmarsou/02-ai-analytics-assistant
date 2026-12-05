# Couche API REST (`app/api` & `app/main.py`)

Ce module expose l'agent analytique LangGraph sous forme de service web HTTP grâce à **FastAPI**.

## Endpoints disponibles

| Méthode | Route | Description |
| :--- | :--- | :--- |
| `GET` | `/health` | Vérifie que le serveur FastAPI répond correctement. |
| `POST` | `/chat` | Reçoit une `question` et un `thread_id`, exécute `ask_agent()` et renvoie la réponse rédigée ainsi que l'éventuel chemin vers le graphique PNG (`chart_path`). |
| `GET` | `/docs` | Documentation interactive Swagger UI générée automatiquement par FastAPI. |
| `GET` | `/static/charts/<fichier>.png` | Accès direct aux graphiques générés par Matplotlib. |

## Lancer le serveur en développement

```bash
uv run uvicorn app.main:app --reload
```