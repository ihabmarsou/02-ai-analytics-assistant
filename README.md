Étape 1 — Environnement & Base de données : Installer les packages Python avec uv add, configurer docker-compose.yml pour PostgreSQL, exécuter data/seed.sql pour peupler les tables et placer les PDF dans data/pdfs/.

Étape 2 — Outil SQL sécurisé & Graphiques (app/tools/sql_tool.py) : Développer la fonction qui lit le schéma des tables, génère du SQL SELECT uniquement (blocage strict de DROP/DELETE/UPDATE), s'auto-corrige si PostgreSQL renvoie une erreur, et produit un graphique.

Étape 3 — Pipeline d'indexation & Outil RAG (app/rag/ingest_pdf.py & app/tools/rag_tool.py) : Créer le script qui charge les PDF dans ChromaDB, puis l'outil qui effectue la recherche sémantique et renvoie les extraits avec leurs sources.

Étape 4 — Cerveau LangGraph & Web (app/agent/graph.py & app/tools/web_tool.py) : Connecter les 3 outils dans un StateGraph LangGraph avec gestion de l'historique de conversation et routage conditionnel.

Étape 5 — API FastAPI, Tests & Déploiement (app/api/routes.py & Dockerfile) : Créer les endpoints REST, ajouter des tests automatisés avec pytest, conteneuriser l'application et la déployer en ligne sur Render ou Cloud Run.