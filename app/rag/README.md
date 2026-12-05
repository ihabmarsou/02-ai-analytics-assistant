# Pipeline d'Indexation Documentaire (`app/rag`)

Ce dossier contient la logique de préparation de la base de connaissances documentaire (**RAG** — *Retrieval-Augmented Generation*). Son rôle est de transformer les fichiers PDF internes de l'entreprise en une base de recherche vectorielle locale (`chroma_db/`), prête à être interrogée par l'outil `app/tools/rag_tool.py`.

| Fichier | Rôle | Exécution |
| :--- | :--- | :--- |
| `__init__.py` | Déclare `app/rag` comme un package Python importable (permet d'exporter `COLLECTION_NAME`). | Automatique à l'import |
| `ingest_pdf.py` | Lit les PDF, les découpe en paragraphes, calcule leurs vecteurs et les enregistre dans ChromaDB. | Manuelle (à chaque ajout ou modification de PDF) |

---

## Architecture et flux d'indexation

Contrairement aux outils appelés à chaque question utilisateur, ce pipeline s'exécute **en amont** (une seule fois lors de l'installation, puis uniquement si les documents changent) :

```text
  [ data/pdfs/*.pdf ]  (3 documents métier : SAV, Logistique, Commissions)
           │
           ▼  1. Extraction (PyPDFLoader)
  [ Texte brut + Métadonnées ]  (source_file, numéro de page)
           │
           ▼  2. Découpage (RecursiveCharacterTextSplitter)
  [ Morceaux / Chunks ]  (600 caractères max, chevauchement de 100 caractères)
           │
           ▼  3. Vectorisation (gemini-embedding-001)
  [ Vecteurs numériques ]  (coordonnées sémantiques dans l'espace vectoriel)
           │
           ▼  4. Persistance sur disque
  [ chroma_db/ ]  (Collection : "olist_business_docs")
```

---

## Explication détaillée de `ingest_pdf.py`

### 1. Constantes de configuration
* **`PDF_DIR = Path("data/pdfs")`** : chemin du dossier source contenant les documents PDF à indexer.
* **`COLLECTION_NAME = "olist_business_docs"`** : nom de la table (collection) dans ChromaDB. Cette constante est importée directement par `app/tools/rag_tool.py` pour garantir que l'indexation et la recherche pointent exactement vers le même espace.

### 2. La fonction `ingest_pdfs() -> None`
C'est la fonction principale du script. Elle orchestre l'indexation complète en 4 étapes :

1. **Vérification et nettoyage (`shutil.rmtree`)**
   * Récupère le dossier de stockage cible (`chroma_db/` par défaut via `get_settings()`).
   * Vérifie la présence d'au moins un fichier `.pdf` dans `data/pdfs/` (lève une erreur `FileNotFoundError` si le dossier est vide).
   * Si un dossier `chroma_db/` existe déjà, il est supprimé avant la reconstruction afin d'éviter d'enregistrer des paragraphes en double.

2. **Lecture des PDF et étiquetage des sources (`PyPDFLoader`)**
   * Parcourt chaque fichier PDF par ordre alphabétique et extrait son texte page par page.
   * Ajoute explicitement la clé `doc.metadata["source_file"] = pdf_path.name` sur chaque page. Cette métadonnée permet à l'agent IA de citer le nom exact du document et le numéro de page dans ses réponses.

3. **Découpage intelligent en morceaux (`RecursiveCharacterTextSplitter`)**
   * Découpe les pages en blocs (*chunks*) de **`chunk_size=600`** caractères maximum, en privilégiant les coupures naturelles (`\n\n`, `\n`, `. `).
   * Applique un chevauchement de **`chunk_overlap=100`** caractères entre deux morceaux consécutifs : la fin d'un bloc est recopiée au début du suivant pour éviter de couper une règle métier ou une condition en deux sans contexte.

4. **Calcul des embeddings et sauvegarde (`Chroma.from_documents`)**
   * Envoie chaque morceau de texte au modèle **`gemini-embedding-001`** (fourni par `get_embeddings()` dans `app/config.py`) pour le convertir en vecteur numérique représentant son sens.
   * Enregistre les textes, leurs vecteurs et leurs métadonnées sur le disque dans `chroma_db/`.

---

## Utilisation

### Lancer ou mettre à jour l'indexation
Exécuter cette commande depuis la racine du projet :

```bash
uv run python -m app.rag.ingest_pdf
```

### Quand relancer ce script ?
* Lors de la **première installation** du projet (après avoir généré les PDF via `data/setup_data.py`).
* Chaque fois qu'un document PDF est **ajouté, modifié ou supprimé** dans `data/pdfs/`.
* Si le dossier `chroma_db/` a été supprimé localement.