"""Script d'indexation des documents PDF métier dans ChromaDB."""

import shutil
from pathlib import Path
from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_chroma import Chroma

from app.config import get_embeddings, get_settings

PDF_DIR = Path("data/pdfs")
COLLECTION_NAME = "olist_business_docs"


def ingest_pdfs() -> None:
    settings = get_settings()
    persist_dir = Path(getattr(settings, "chroma_persist_dir", "chroma_db"))

    pdf_files = sorted(PDF_DIR.glob("*.pdf"))
    if not pdf_files:
        raise FileNotFoundError(f"Aucun fichier PDF trouvé dans {PDF_DIR}")

    if persist_dir.exists():
        shutil.rmtree(persist_dir)

    raw_documents = []
    for pdf_path in pdf_files:
        print(f"Lecture de {pdf_path.name}...")
        loader = PyPDFLoader(str(pdf_path))
        docs = loader.load()
        for doc in docs:
            doc.metadata["source_file"] = pdf_path.name
        raw_documents.extend(docs)

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=600,
        chunk_overlap=100,
        separators=["\n\n", "\n", ". ", " ", ""],
    )
    chunks = splitter.split_documents(raw_documents)
    print(f"Découpage terminé : {len(chunks)} morceaux générés à partir de {len(pdf_files)} PDF.")

    Chroma.from_documents(
        documents=chunks,
        embedding=get_embeddings(),
        collection_name=COLLECTION_NAME,
        persist_directory=str(persist_dir),
    )
    print(f"Indexation terminée dans '{persist_dir}/' (collection '{COLLECTION_NAME}').")


if __name__ == "__main__":
    ingest_pdfs()