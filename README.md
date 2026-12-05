# AI E-Commerce Analytics Assistant (Olist)

Assistant analytique conversationnel conçu pour interroger les données e-commerce **Olist**. Il combine trois sources d'information complémentaires orchestrées de manière autonome par un agent **LangGraph** propulsé par **Gemini** et exposé via une API REST **FastAPI** :

1. **Text-to-SQL sécurisé (`PostgreSQL`)** : traduction des questions métier en requêtes `SELECT` en lecture seule avec auto-correction (jusqu'à 3 tentatives) et génération automatique de graphiques **Matplotlib** (`.png`).
2. **Recherche documentaire RAG (`ChromaDB`)** : interrogation sémantique des politiques internes PDF (SAV et retours, délais logistiques par État brésilien, grille des commissions) avec citation du document et de la page.
3. **Recherche externe temps réel (`Tavily`)** : récupération de données d'actualité absentes des bases internes (taux de change BRL/EUR, contexte marché).

---

## Architecture du système

```text
  [ Client / Swagger UI (/docs) ]
                 │
                 ▼  POST /chat {"question": "...", "thread_id": "..."}
┌─────────────────────────────────────────────────────────────────┐
│                    API REST FastAPI (app/main.py)               │
└─────────────────────────────────────────────────────────────────┘
                 │
                 ▼
┌─────────────────────────────────────────────────────────────────┐
│             Orchestrateur LangGraph (app/agent/graph.py)        │
│             • Cerveau : Gemini + MemorySaver (session)          │
└─────────────────────────────────────────────────────────────────┘
         │                       │                       │
         ▼                       ▼                       ▼
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│   sql_tool.py   │     │   rag_tool.py   │     │   web_tool.py   │
│  PostgreSQL 16  │     │    ChromaDB     │     │   Tavily API    │
│  + Charts PNG   │     │  (3 PDF Olist)  │     │ (Web temps réel)│
└─────────────────┘     └─────────────────┘     └─────────────────┘
```

---

## Stack technique

| Composant | Technologie | Rôle |
| :--- | :--- | :--- |
| **Orchestration IA** | LangGraph & LangChain | Boucle décisionnelle multi-outils (`StateGraph`) et mémoire de session (`MemorySaver`) |
| **Modèles IA** | Google Gemini (`gemini-3.5-flash-lite` & `gemini-embedding-001`) | Génération SQL structurée, synthèse des réponses et embeddings vectoriels |
| **Base analytique** | PostgreSQL, SQLAlchemy, Pandas | Stockage des 8 tables Olist et exécution des requêtes en lecture seule |
| **Visualisation** | Matplotlib | Génération automatique de courbes temporelles et graphiques en barres (`static/charts/`) |
| **Base vectorielle** | ChromaDB, PyPDF | Indexation et recherche par similarité sémantique dans les PDF internes |
| **Recherche Web** | Tavily Python SDK | Extraction de résultats web sourcés par URL |
| **API & Validation** | FastAPI, Uvicorn, Pydantic | Exposition des endpoints `/health`, `/chat`, `/static` et documentation `/docs` |
| **Tests & Gestionnaire** | `uv`, `pytest` | Gestion de l'environnement virtuel, des dépendances et des tests automatisés |

---

## Structure du projet

```text
02-ai-analytics-assistant/
├── app/
│   ├── agent/
│   │   ├── graph.py          # Graphe LangGraph, boucle outils et mémoire par thread_id
│   │   ├── prompts.py        # Consignes système (System Prompt) de l'agent
│   │   ├── state.py          # Définition de l'état partagé du graphe
│   │   └── README.md         # Documentation de l'orchestration
│   ├── api/
│   │   ├── routes.py         # Endpoints FastAPI (/health, /chat) et schémas Pydantic
│   │   └── README.md         # Documentation des routes HTTP
│   ├── rag/
│   │   ├── ingest_pdf.py     # Pipeline de découpage et vectorisation des PDF vers ChromaDB
│   │   └── README.md         # Documentation du pipeline RAG
│   ├── tools/
│   │   ├── sql_tool.py       # Text-to-SQL sécurisé, auto-correction et graphiques PNG
│   │   ├── rag_tool.py       # Recherche vectorielle dans ChromaDB
│   │   ├── web_tool.py       # Recherche web externe via Tavily
│   │   └── README.md         # Documentation détaillée des 3 outils
│   ├── config.py             # Chargement des variables .env et initialisation des modèles Gemini
│   └── main.py               # Point d'entrée FastAPI et montage des fichiers statiques
├── data/
│   ├── pdfs/                 # Documents internes métier (SAV, Logistique, Commissions)
│   └── setup_data.py         # Script d'alimentation de PostgreSQL et génération des PDF
├── tests/
│   └── test_app.py           # Tests unitaires et d'intégration (API, sécurité SQL, ChromaDB)
├── static/charts/            # Graphiques PNG générés dynamiquement par l'outil SQL
├── pyproject.toml            # Dépendances et configuration pytest (gérées par uv)
└── README.md                 # Documentation principale
```

---

## Installation et démarrage rapide

### 1. Prérequis
* **Python 3.12+** et **[uv](https://docs.astral.sh/uv/)** installés.
* Une instance **PostgreSQL** active (port `5433` par défaut).
* Une clé API **Google Gemini** et une clé API **Tavily**.

### 2. Installation des dépendances
```bash
uv sync
```

### 3. Configuration des variables d'environnement
Créer un fichier `.env` à la racine du projet :

```env
GOOGLE_API_KEY="votre_cle_gemini"
TAVILY_API_KEY="votre_cle_tavily"
DATABASE_URL="postgresql+psycopg2://postgres:postgres@localhost:5433/olist_db"
CHROMA_PERSIST_DIR="chroma_db"
```

### 4. Initialisation des données et de l'index vectoriel
```bash
# Charger les tables Olist dans PostgreSQL et générer les PDF métier
uv run python data/setup_data.py

# Découper et indexer les PDF dans ChromaDB
uv run python -m app.rag.ingest_pdf
```

### 5. Lancer le serveur FastAPI
```bash
uv run uvicorn app.main:app --reload
```

L'interface interactive Swagger UI est ensuite accessible à l'adresse : **`http://127.0.0.1:8000/docs`**.

---

## Exécuter les tests automatisés

La suite de tests vérifie l'endpoint `/health`, les garde-fous anti-mutation de `sql_tool.py` (`DROP`, `DELETE`, `UPDATE`, injections `;`) et la présence de l'index vectoriel ChromaDB :

```bash
uv run python -m pytest -v
```

---

## Exemples de requêtes (`POST /chat`)

### Question analytique avec graphique (SQL)
```json
{
  "question": "Quelles sont les 5 meilleures catégories de produits par chiffre d'affaires ?",
  "thread_id": "demo_1"
}
```
> Renvoie le classement chiffré dans `answer` et le chemin de l'image générée dans `chart_path` (consultable sur `http://127.0.0.1:8000/<chart_path>`).

### Question hybride croisant base de données et règlement interne (SQL + RAG)
```json
{
  "question": "Quel est le chiffre d'affaires de health_beauty et quelles sont les règles de retour pour cette catégorie ?",
  "thread_id": "demo_2"
}
```
> L'agent interroge PostgreSQL (`1 258 681,49 BRL`), puis consulte `01_politique_sav_retours.pdf` pour rappeler le délai de rétractation de 7 jours et l'exclusion des articles d'hygiène descellés.

### Question de suivi avec conversion de devise (Mémoire + Web)
```json
{
  "question": "Convertis ce montant en euros au taux de change actuel.",
  "thread_id": "demo_2"
}
```
> Grâce à `MemorySaver` (`thread_id: "demo_2"`), l'agent retrouve le montant précédent, récupère le taux BRL/EUR via Tavily et calcule l'équivalent en euros en citant l'URL source.