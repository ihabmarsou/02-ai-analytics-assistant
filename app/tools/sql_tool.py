import re
import uuid
from decimal import Decimal
from pathlib import Path
import pandas as pd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from pydantic import BaseModel, Field
from sqlalchemy import inspect, text
from langchain_core.tools import tool
from langchain_core.messages import SystemMessage, HumanMessage, AIMessage

from app.config import get_db_engine, get_llm, get_settings

FORBIDDEN_SQL = re.compile(
    r"\b(INSERT|UPDATE|DELETE|DROP|ALTER|TRUNCATE|CREATE|GRANT|REVOKE|COPY|EXECUTE)\b",
    flags=re.IGNORECASE,
)


class SQLQueryOutput(BaseModel):
    sql: str = Field(
        description="Une seule requête PostgreSQL SELECT ou WITH valide, sans commentaire ni point-virgule final."
    )


def get_database_schema() -> str:
    """Retourne la structure des tables PostgreSQL et leurs règles métier."""
    engine = get_db_engine()
    inspector = inspect(engine)
    lines = []

    for table_name in sorted(inspector.get_table_names()):
        cols = [
            f"{col['name']} ({col['type']})"
            for col in inspector.get_columns(table_name)
        ]
        lines.append(f"- {table_name}: {', '.join(cols)}")

    business_notes = (
        "\nNotes métier importantes :\n"
        "- orders.order_purchase_timestamp : date d'achat de la commande.\n"
        "- order_items.price : prix du produit hors frais de port (en BRL) ; freight_value : frais de livraison.\n"
        "- products.product_category_name est en portugais : fais un LEFT JOIN avec category_translation "
        "sur product_category_name pour afficher COALESCE(category_translation.product_category_name_english, products.product_category_name).\n"
        "- customers.customer_state : code État brésilien sur 2 lettres (ex: SP, RJ, MG).\n"
    )
    return "\n".join(lines) + business_notes


def validate_read_only_sql(raw_sql: str) -> str:
    """Nettoie la requête générée et vérifie qu'elle est strictement en lecture seule."""
    cleaned = re.sub(r"```(?:sql)?|```", "", raw_sql, flags=re.IGNORECASE).strip()
    cleaned = re.sub(r"^(?:\s*--[^\n]*\n|\s*/\*[\s\S]*?\*/)+", "", cleaned).strip()
    cleaned = cleaned.rstrip(";").strip()

    if ";" in cleaned:
        raise ValueError("Les requêtes SQL multiples sont interdites.")
    if not re.match(r"^(SELECT|WITH)\b", cleaned, flags=re.IGNORECASE):
        raise ValueError(f"Seules les requêtes SELECT sont autorisées (reçu : {cleaned[:60]}...).")
    if FORBIDDEN_SQL.search(cleaned):
        raise ValueError("Commande SQL de modification détectée et bloquée.")

    return cleaned


def generate_chart_if_applicable(df: pd.DataFrame, title: str) -> str | None:
    """Génère un graphique PNG si le résultat comporte au moins 2 lignes et une métrique numérique."""
    if len(df) < 2 or len(df.columns) < 2:
        return None

    plot_df = df.head(15).copy()

    for col in plot_df.columns:
        if plot_df[col].apply(lambda v: isinstance(v, Decimal)).any():
            plot_df[col] = plot_df[col].astype(float)

    numeric_cols = plot_df.select_dtypes(include="number").columns.tolist()
    non_numeric_cols = [c for c in plot_df.columns if c not in numeric_cols]

    if not numeric_cols or not non_numeric_cols:
        return None

    x_col = non_numeric_cols[0]
    y_col = numeric_cols[0]

    settings = get_settings()
    charts_path = Path(settings.charts_dir)
    charts_path.mkdir(parents=True, exist_ok=True)
    file_path = charts_path / f"chart_{uuid.uuid4().hex[:8]}.png"

    fig, ax = plt.subplots(figsize=(9, 4.5))
    x_labels = plot_df[x_col].astype(str)

    if any(k in x_col.lower() for k in ("date", "month", "mois", "year", "annee", "day")):
        ax.plot(x_labels, plot_df[y_col], marker="o", linewidth=2, color="#2563eb")
        plt.xticks(rotation=45, ha="right")
    else:
        ax.barh(x_labels[::-1], plot_df[y_col][::-1], color="#2563eb")

    ax.set_title(title[:70], fontsize=11, fontweight="bold")
    ax.set_xlabel(y_col)
    ax.grid(axis="x" if ax.patches else "y", linestyle="--", alpha=0.4)
    plt.tight_layout()
    plt.savefig(file_path, dpi=140)
    plt.close(fig)

    return str(file_path).replace("\\", "/")


@tool
def query_sales_database(question: str) -> str:
    """Interroge la base de données PostgreSQL des ventes e-commerce (commandes, produits, clients,
    paiements, avis, vendeurs) pour obtenir des chiffres, classements ou évolutions temporelles,
    et génère un graphique lorsque cela est pertinent."""
    structured_llm = get_llm(temperature=0.0).with_structured_output(SQLQueryOutput)
    engine = get_db_engine()
    schema = get_database_schema()

    system_prompt = (
        "Tu es un expert PostgreSQL. Traduis la question analytique en UNE SEULE requête SQL SELECT valide.\n"
        "Règles strictes :\n"
        "1. Utilise exclusivement SELECT ou WITH (jamais INSERT/UPDATE/DELETE/DROP).\n"
        "2. Limite les résultats à 20 lignes maximum (LIMIT 20) sauf si c'est déjà agrégé.\n"
        "3. Arrondis les montants financiers avec ROUND(CAST(val AS numeric), 2).\n\n"
        f"Schéma de la base :\n{schema}"
    )

    messages = [
        SystemMessage(content=system_prompt),
        HumanMessage(content=f"Question : {question}"),
    ]

    last_error = ""
    for _ in range(3):
        generated_sql = ""
        try:
            structured_response: SQLQueryOutput = structured_llm.invoke(messages)
            generated_sql = structured_response.sql
            sql_query = validate_read_only_sql(generated_sql)

            with engine.connect() as conn:
                df = pd.read_sql_query(text(sql_query), conn)

            if df.empty:
                return f"Requête exécutée :\n{sql_query}\n\nRésultat : aucune donnée trouvée."

            chart_path = generate_chart_if_applicable(df, question)
            table_preview = df.to_markdown(index=False)
            result = (
                f"Requête SQL exécutée :\n```sql\n{sql_query}\n```\n\n"
                f"Résultats ({len(df)} lignes) :\n{table_preview}"
            )
            if chart_path:
                result += f"\n\nGraphique généré : {chart_path}"
            return result

        except Exception as exc:
            last_error = str(exc)
            if generated_sql:
                messages.append(AIMessage(content=generated_sql))
            messages.append(
                HumanMessage(
                    content=(
                        f"La tentative précédente a échoué avec l'erreur : {last_error}\n"
                        "Corrige la requête SQL PostgreSQL (SELECT ou WITH uniquement)."
                    )
                )
            )

    return f"Impossible d'exécuter une requête SQL valide après 3 tentatives. Dernière erreur : {last_error}"