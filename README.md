# AI E-Commerce Analytics Assistant (Text-to-SQL + RAG + LangGraph)

Assistant analytique hybride capable de répondre à des questions métier en langage naturel en croisant **trois sources d'information** :
1. **Données transactionnelles (PostgreSQL)** : génération dynamique de requêtes SQL `SELECT` sécurisées sur le jeu de données e-commerce Olist (~100 000 commandes) avec création automatique de graphiques.
2. **Base documentaire interne (RAG / ChromaDB)** : recherche sémantique avec citations de sources dans les procédures internes de l'entreprise (SAV, logistique par État, grille des commissions).
3. **Recherche Web (Tavily)** : enrichissement contextuel externe lorsque la réponse nécessite des informations hors périmètre interne.

---

## Architecture du système

```text
Utilisateur (Question métier)
         │
         ▼
  [ Agent LangGraph ]  ◄── Orchestration & choix des outils (Gemini)
    ├──► Outil SQL (app/tools/sql_tool.py) ──► PostgreSQL 16 (port 5433) + Graphiques PNG
    ├──► Outil RAG (app/tools/rag_tool.py) ──► ChromaDB (3 PDF métier internes)
    └──► Outil Web (app/tools/web_tool.py) ──► API Tavily Search
```

---

## Stack technique

* **Langage & Gestionnaire de paquets** : Python 3.12, `uv`
* **Orchestration IA & LLM** : LangGraph, LangChain, Google Gemini (`gemini-3.5-flash-lite`, `gemini-embedding-001`)
* **Base de données relationnelle** : PostgreSQL 16 (Docker), SQLAlchemy, Psycopg 3, Pandas
* **Base vectorielle & PDF** : ChromaDB, PyPDF, FPDF2
* **Visualisation & API** : Matplotlib, FastAPI, Uvicorn, Pydantic Settings

---

## État d'avancement du projet

- [x] **Étape 1 — Infrastructure & Configuration** : structure modulaire, gestion des dépendances via `uv`, validation stricte des variables d'environnement via `pydantic-settings` (aucun secret en dur).
- [x] **Étape 2 — Pipeline de données & Outil SQL** : déploiement de PostgreSQL sous Docker (port `5433`), ingestion des 8 tables Olist, génération de 3 PDF métier, outil Text-to-SQL en lecture seule avec auto-correction et génération automatique de graphiques PNG.
- [ ] **Étape 3 — Pipeline RAG** : découpage (*chunking*), vectorisation des PDF dans ChromaDB et outil de recherche documentaire avec citations.
- [ ] **Étape 4 — Graphe d'agent & Recherche Web** : assemblage du workflow LangGraph multi-outils et intégration de Tavily.
- [ ] **Étape 5 — API REST & Déploiement** : exposition via FastAPI (`/chat`), suite de tests `pytest` et conteneurisation complète.

---

## Structure du projet

```text
02-ai-analytics-assistant/
├── app/
│   ├── agent/              # Définition du graphe LangGraph et du prompt système
│   ├── api/                # Endpoints FastAPI
│   ├── rag/                # Script d'ingestion et d'indexation des PDF dans ChromaDB
│   ├── tools/
│   │   ├── sql_tool.py     # Outil Text-to-SQL sécurisé + génération de graphiques
│   │   ├── rag_tool.py     # Outil de recherche vectorielle dans les PDF (à venir)
│   │   └── web_tool.py     # Outil de recherche web Tavily (à venir)
│   └── config.py           # Configuration centralisée (Pydantic Settings) et fabriques LLM/DB
├── data/
│   ├── raw/                # Fichiers CSV bruts Kaggle Olist (ignorés par Git)
│   ├── pdfs/               # Documents métier générés automatiquement
│   └── setup_data.py       # Script d'import PostgreSQL + génération des PDF
├── static/
│   └── charts/             # Graphiques PNG générés dynamiquement (ignorés par Git)
├── docker-compose.yml      # Service PostgreSQL 16 (port externe 5433)
├── pyproject.toml          # Dépendances Python gérées par uv
├── .env.example            # Modèle des variables d'environnement requises
└── README.md
```

---

## Installation et démarrage rapide

### 1. Prérequis
* Python 3.12+ et [`uv`](https://docs.astral.sh/uv/)
* Docker Desktop (pour PostgreSQL)
* Une clé API Google Gemini (`GOOGLE_API_KEY`) et une clé API Tavily (`TAVILY_API_KEY`)

### 2. Cloner le dépôt et installer les dépendances
```bash
git clone <url-de-ton-repo>
cd 02-ai-analytics-assistant
uv sync
```

### 3. Configurer les variables d'environnement
Copier le fichier modèle et renseigner vos identifiants :
```bash
cp .env.example .env
```

Variables requises dans `.env` :
```env
GOOGLE_API_KEY=votre_cle_gemini
GEMINI_MODEL=gemini-3.5-flash-lite
GEMINI_EMBEDDING_MODEL=gemini-embedding-001
TAVILY_API_KEY=votre_cle_tavily

POSTGRES_USER=postgres
POSTGRES_PASSWORD=postgres
POSTGRES_DB=analytics_db
POSTGRES_HOST=localhost
POSTGRES_PORT=5433
```

### 4. Démarrer PostgreSQL et charger les données
1. Placer les 8 fichiers CSV du dataset [Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) dans `data/raw/`.
2. Lancer le conteneur PostgreSQL et exécuter le script d'initialisation :
```bash
docker compose up -d
uv run python data/setup_data.py
```

---

## Tester l'outil SQL dès maintenant

```bash
uv run python -c "from app.tools.sql_tool import query_sales_database; print(query_sales_database.invoke('Top 5 des categories de produits par chiffre d affaires total'))"
```

Cette commande inspecte le schéma PostgreSQL, génère la requête `SELECT` via Gemini, exécute le calcul sur la base et sauvegarde un graphique en barres dans `static/charts/`.