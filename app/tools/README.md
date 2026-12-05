# Outils de l'Agent (`app/tools`)

Ce dossier regroupe les outils Python décorés avec `@tool` (LangChain) que l'agent LangGraph peut appeler de manière autonome selon la nature de la question posée par l'utilisateur.

| Fichier | Fonction exposée | Source interrogée | État |
| :--- | :--- | :--- | :--- |
| `sql_tool.py` | `query_sales_database` | Base PostgreSQL Olist (8 tables) + Graphiques PNG | **Implémenté** |
| `rag_tool.py` | `search_company_documents` | Base vectorielle ChromaDB (3 PDF métier internes) | **Implémenté** |
| `web_tool.py` | `search_web` | Moteur de recherche Tavily | **Implémenté** |

---

## 1. `sql_tool.py` — Text-to-SQL sécurisé & Graphiques

blabla:
Ce fichier reçoit une question en français, récupère la structure de la base (noms des tables et des colonnes) ainsi que les règles métier associées (traduction des catégories, devises, etc.), et envoie le tout à l'IA pour qu'elle génère une requête SQL. Ce code passe ensuite par un filtre qui nettoie la mise en forme (balises Markdown, commentaires) et vérifie la sécurité afin d'interdire toute suppression ou modification. PostgreSQL exécute alors la requête — et s'il détecte une erreur de syntaxe, l'erreur est renvoyée à l'IA pour qu'elle se corrige (jusqu'à 3 essais). Enfin, si le tableau de résultats contient plusieurs lignes chiffrées, Python trace automatiquement un graphique PNG et renvoie le SQL, le tableau et le chemin de l'image.
blabla:

### Rôle
Permet à l'assistant de répondre aux questions chiffrées (chiffre d'affaires, volumes de commandes, classements, évolutions temporelles) en traduisant le langage naturel en requête PostgreSQL `SELECT`, tout en générant automatiquement un graphique lorsque les résultats s'y prêtent.

### Architecture et flux d'exécution

```text
  [ Question en français ]
             │
             ▼
┌─────────────────────────────────────────────────────────────────────────┐
│ 1. Inspection du schéma : get_database_schema()                         │
│    • Lit dynamiquement les 8 tables et colonnes dans PostgreSQL         │
│    • Ajoute les règles métier (traduction des catégories, devises)      │
└─────────────────────────────────────────────────────────────────────────┘
             │ (Schéma + Question)
             ▼
┌─────────────────────────────────────────────────────────────────────────┐
│ 2. Génération SQL : query_sales_database() ──► Gemini (SQLQueryOutput)  │
│    • Contraint le LLM à renvoyer uniquement du code SQL structuré       │
└─────────────────────────────────────────────────────────────────────────┘
             │ (Requête brute)
             ▼
┌─────────────────────────────────────────────────────────────────────────┐
│ 3. Sas de sécurité : validate_read_only_sql()                           │
│    • Nettoie les balises ```sql, commentaires -- et point-virgule ;     │
│    • Vérifie l'en-tête SELECT/WITH et bloque DELETE/UPDATE/DROP/INSERT  │
└─────────────────────────────────────────────────────────────────────────┘
             │ (Requête validée)
             ▼
     [ PostgreSQL (5433) ] ──── Erreur SQL ? ────► Retour à l'étape 2
             │                                    (Auto-correction : max 3 essais)
             │ (DataFrame Pandas)
             ▼
┌─────────────────────────────────────────────────────────────────────────┐
│ 4. Visualisation : generate_chart_if_applicable()                       │
│    • Si >= 2 lignes et colonnes chiffrées ──► Sauvegarde un PNG         │
└─────────────────────────────────────────────────────────────────────────┘
             │
             ▼
  [ Sortie renvoyée à l'agent ]
  Requête SQL + Tableau Markdown + Chemin du graphique (static/charts/...)
```

### Détail des composants du fichier

- **`SQLQueryOutput` (Modèle Pydantic)** : impose une sortie structurée (`with_structured_output`) à Gemini pour récupérer directement le code SQL dans un attribut `.sql`, sans texte explicatif autour.
- **`get_database_schema()`** : utilise `sqlalchemy.inspect` pour lister les tables et colonnes actuelles de la base, puis complète cette structure avec les règles métier spécifiques au dataset Olist (jointure avec `category_translation` pour traduire les catégories portugaises en anglais, distinction entre `price` et `freight_value`).
- **`validate_read_only_sql(raw_sql)`** : nettoie la syntaxe générée et applique trois contrôles en lecture seule :
  1. Interdiction des requêtes multiples (rejet si présence d'un `;` interne).
  2. Obligation de démarrer par `SELECT` ou `WITH`.
  3. Filtrage par expression régulière (`FORBIDDEN_SQL`) bloquant les mots-clés `INSERT`, `UPDATE`, `DELETE`, `DROP`, `ALTER`, `TRUNCATE`, `CREATE`, `GRANT`, `REVOKE`, `COPY` et `EXECUTE`.
- **`generate_chart_if_applicable(df, title)`** : convertit les colonnes `Decimal` issues de PostgreSQL en `float`, détecte automatiquement l'axe catégoriel/temporel et l'axe numérique, puis génère un graphique Matplotlib enregistré dans `static/charts/chart_<id>.png` :
  - **Courbe (`ax.plot`)** si la colonne d'abscisse correspond à une dimension temporelle (`date`, `month`, `year`...).
  - **Barres horizontales (`ax.barh`)** pour les classements et comparaisons par catégorie ou État.
- **`query_sales_database(question)`** : point d'entrée exposé à l'agent (`@tool`). Orchestre l'appel au LLM, la validation, l'exécution SQLAlchemy/Pandas et intègre une **boucle d'auto-correction sur 3 tentatives** : si PostgreSQL retourne une erreur, le message d'erreur est renvoyé à Gemini pour qu'il corrige sa requête.

### Tester l'outil isolément

```bash
uv run python -c "from app.tools.sql_tool import query_sales_database; print(query_sales_database.invoke('Top 5 des categories de produits par chiffre d affaires total'))"
```

---

## 2. `rag_tool.py` — Recherche sémantique dans les PDF (`RAG`)

blabla:
Pour vulgariser, le RAG (*Retrieval-Augmented Generation*) consiste à rassembler les documents internes d'une entreprise, à découper chaque fichier en sous-parties (morceaux de texte), à convertir ces morceaux en vecteurs numériques (*embeddings*) et à les placer dans un espace vectoriel (`chroma_db/`). Lorsqu'une question arrive, elle est projetée dans ce même espace vectoriel : on sélectionne uniquement les embeddings les plus proches du sens de la question, et on renvoie les textes associés avec leurs informations d'origine (nom du fichier PDF et numéro de page).

Concrètement, le processus se divise en deux étapes :
- **Le « R » (*Retrieval* — Récupération) :** assuré par `app/rag/ingest_pdf.py` (indexation préalable des PDF) puis par `app/tools/rag_tool.py` (recherche des 4 passages les plus proches et renvoi des extraits sourcés).
- **Le « G » (*Generation* — Génération) :** assuré ensuite par l'agent (`app/agent/graph.py`), qui lit ces 4 extraits bruts et rédige une réponse claire et synthétique en français tout en citant ses sources.
blabla:

### Rôle
Permet de retrouver les règles internes de l'entreprise (politique SAV et garanties, surcoûts logistiques par État brésilien, grille des commissions par catégorie) en citant le nom du fichier PDF et le numéro de page.

### Flux d'exécution
```text
Préparation (une fois) : data/pdfs/*.pdf ──► PyPDFLoader ──► Chunks (600 car.) ──► ChromaDB (chroma_db/)

À chaque question      : [Question] ──► Embeddings Gemini ──► similarity_search(k=4) ──► Extraits + Sources
```

### Composants clés
- **`app/rag/ingest_pdf.py`** : script d'indexation qui découpe les PDF en morceaux de 600 caractères (chevauchement de 100 caractères) et stocke leurs vecteurs (`gemini-embedding-001`) dans la collection `olist_business_docs`.
- **`search_company_documents(query)`** : interroge ChromaDB pour extraire les 4 passages les plus proches sémantiquement et formate chaque résultat avec `[Source : <fichier>, Page <n>]`.

### Test isolé
```bash
# 1. Indexer les PDF (si chroma_db/ n'existe pas encore)
uv run python -m app.rag.ingest_pdf

# 2. Tester la recherche
uv run python -c "from app.tools.rag_tool import search_company_documents; print(search_company_documents.invoke('Quelle est la garantie pour computers_accessories ?'))"
```

---

## 3. `web_tool.py` — Recherche externe (Tavily)

blabla:
Ce fichier joue le rôle de fenêtre sur Internet : lorsque l'utilisateur pose une question qui nécessite une information externe ou en temps réel absente de PostgreSQL et des PDF internes (comme le taux de change actuel BRL/EUR), l'agent envoie une requête à l'API Tavily. Contrairement à un moteur de recherche classique qui renvoie des pages HTML encombrées, Tavily visite les sites, extrait uniquement le contenu utile et renvoie les 3 meilleurs résultats accompagnés de leurs URL sources afin que Gemini puisse effectuer son calcul et citer ses références.
blabla:

### Rôle
Fournit un accès aux données externes ou d'actualité absentes de PostgreSQL et des PDF internes (taux de change BRL/EUR, contexte macroéconomique e-commerce, réglementation).

### Flux d'exécution
```text
[Question externe] ──► TavilyClient.search(max_results=3) ──► Top 3 résultats (Titre + URL + Extrait)
```

### Composants clés
- **`search_web(query)`** : appelle l'API Tavily via la clé `TAVILY_API_KEY` configurée dans `.env` et renvoie jusqu'à 3 résultats sourcés par URL.

### Test isolé
```bash
uv run python -c "from app.tools.web_tool import search_web; print(search_web.invoke('Taux de change actuel 1 BRL en EUR'))"
```