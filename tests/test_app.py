"""Tests unitaires et d'intégration de base pour l'assistant Olist."""

from pathlib import Path
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.tools.sql_tool import validate_read_only_sql

client = TestClient(app)


def test_health_endpoint():
    """Vérifie que l'API FastAPI démarre et répond sur /health."""
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_sql_allows_select():
    """Vérifie qu'une requête SELECT propre est acceptée par le filtre SQL."""
    query = "```sql\nSELECT COUNT(*) FROM orders;\n```"
    cleaned = validate_read_only_sql(query)
    assert cleaned == "SELECT COUNT(*) FROM orders"


@pytest.mark.parametrize(
    "malicious_query",
    [
        "DROP TABLE orders",
        "DELETE FROM customers WHERE customer_id = '123'",
        "UPDATE orders SET order_status = 'canceled'",
        "SELECT * FROM orders; DROP TABLE orders",
    ],
)
def test_sql_blocks_mutations(malicious_query: str):
    """Vérifie que toute tentative de modification ou d'injection est bloquée."""
    with pytest.raises(ValueError):
        validate_read_only_sql(malicious_query)


def test_chroma_index_exists():
    """Vérifie que la base vectorielle ChromaDB a bien été générée."""
    assert Path("chroma_db").exists()