# Orchestration de l'Agent (`app/agent`)

Ce dossier contient le moteur décisionnel de l'assistant construit avec **LangGraph**. Il relie le modèle **Gemini** aux trois outils du dossier `app/tools` afin de répondre aux questions simples comme aux requêtes hybrides croisant plusieurs sources.

## Fichiers du dossier

| Fichier | Rôle |
| :--- | :--- |
| `graph.py` | Construit et compile le graphe cyclique `StateGraph` avec mémoire (`MemorySaver`) et expose `ask_agent()`. |
| `prompts.py` | Centralise les consignes métier (`SYSTEM_PROMPT`) guidant le choix des outils et la citation des sources. |
| `state.py` | Définit la structure d'état (`AgentState` / `MessagesState`) qui circule entre les nœuds du graphe. |

---

## Architecture du graphe LangGraph

```text
  [ Question utilisateur ]
             │
             ▼
┌─────────────────────────┐
│     Nœud : agent        │ ◄──────────────────────────────┐
│  Gemini lit la question │                                │
│  et ses 3 outils        │                                │
└─────────────────────────┘                                │
             │                                             │
             ▼                                             │
    Besoin d'un outil ? ──── Oui ────► ┌─────────────────────────┐
  (tools_condition)                     │     Nœud : tools        │
             │                          │  Exécute SQL / RAG / Web│
            Non                         └─────────────────────────┘
             │
             ▼
  [ Réponse finale rédigée ]
```

### Fonctionnement détaillé de `graph.py`

* **`TOOLS`** : liste des trois fonctions exposées au LLM (`query_sales_database`, `search_company_documents`, `search_web`). Gemini analyse leurs *docstrings* pour sélectionner l'outil adapté.
* **`build_agent_graph()`** :
  * Attache les outils au modèle Gemini (`temperature=0.0`) via `.bind_tools(TOOLS)`.
  * Configure le routage conditionnel `tools_condition` : tant que Gemini estime qu'une donnée manque, le graphe boucle vers `ToolNode(TOOLS)` ; dès qu'il dispose de tous les éléments, il rédige la réponse finale.
  * Active **`MemorySaver`** pour conserver l'historique des échanges par identifiant de session (`thread_id`).
* **`ask_agent(question, thread_id)`** : point d'entrée appelé par l'API FastAPI. Il invoque le graphe sur la session demandée, isole les messages du dernier tour de conversation, détecte si un graphique `static/charts/chart_<id>.png` a été généré et retourne un dictionnaire `{"answer": ..., "chart_path": ...}`.

---

## Tester l'agent multi-outils isolément

```bash
uv run python -c "from app.agent.graph import ask_agent; res = ask_agent('Quel est le chiffre d affaires de health_beauty et quelles sont les regles de retour pour cette categorie ?'); print(res['answer']); print('Graphique :', res['chart_path'])"
```