# Couche API REST (`app/api` & `app/main.py`)

Ce module expose l'agent analytique LangGraph sous forme de service web HTTP grâce à **FastAPI**, avec validation stricte des entrées/sorties via **Pydantic** et documentation interactive **Swagger UI**.

## Fichiers concernés

| Fichier | Rôle |
| :--- | :--- |
| `app/api/routes.py` | Définit le routeur FastAPI, les modèles `ChatRequest` / `ChatResponse` et les endpoints `/health` et `/chat`. |
| `app/main.py` | Initialise l'application `FastAPI`, crée le dossier `static/charts/`, monte les fichiers statiques sur `/static` et enregistre les routes. |

---

## Endpoints disponibles

| Méthode | Route | Description |
| :--- | :--- | :--- |
| `GET` | `/health` | Vérifie que le serveur FastAPI est opérationnel (`{"status": "ok"}`). |
| `POST` | `/chat` | Transmet une `question` et un `thread_id` à `ask_agent()` et renvoie la réponse rédigée ainsi que l'éventuel chemin du graphique PNG (`chart_path`). |
| `GET` | `/docs` | Interface web interactive Swagger UI pour tester l'API depuis un navigateur. |
| `GET` | `/static/charts/<fichier>.png` | Accès direct aux graphiques générés par Matplotlib. |

### Schémas de données (`routes.py`)

* **`ChatRequest`** :
  * `question` (`str`, minimum 2 caractères) : question métier en langage naturel.
  * `thread_id` (`str`, défaut `"default"`) : identifiant de conversation permettant à `MemorySaver` de conserver le contexte entre plusieurs appels successifs.
* **`ChatResponse`** :
  * `answer` (`str`) : réponse synthétique rédigée par l'agent avec citation des sources.
  * `chart_path` (`str | None`) : chemin relatif vers le graphique PNG s'il a été généré, sinon `null`.
  * `thread_id` (`str`) : rappel de l'identifiant de session utilisé.

---

## Lancer et tester le serveur

### Démarrer le serveur (depuis la racine du projet)
```bash
uv run uvicorn app.main:app --reload
```

### Tester via PowerShell
```powershell
$body = @{
    question  = "Quelles sont les 5 meilleures catégories par chiffre d'affaires ?"
    thread_id = "session_1"
} | ConvertTo-Json

Invoke-RestMethod -Uri "[http://127.0.0.1:8000/chat](http://127.0.0.1:8000/chat)" -Method Post -ContentType "application/json" -Body $body
```