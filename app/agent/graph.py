"""Orchestration de l'agent analytique multi-outils avec LangGraph."""

import re
from langchain_core.messages import HumanMessage, SystemMessage, ToolMessage
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode, tools_condition

from app.config import get_llm
from app.tools.rag_tool import search_company_documents
from app.tools.sql_tool import query_sales_database
from app.tools.web_tool import search_web

TOOLS = [
    query_sales_database,
    search_company_documents,
    search_web,
]

SYSTEM_PROMPT = """Tu es un assistant analytique e-commerce senior pour la marketplace Olist.
Tu disposes de trois outils spécialisés pour répondre avec exactitude aux questions métier :
1. `query_sales_database` : pour tous les chiffres, classements, volumes de commandes et évolutions issus de la base PostgreSQL.
2. `search_company_documents` : pour les règles internes (politique SAV/retours, délais et surcoûts logistiques par État, grille des commissions).
3. `search_web` : uniquement pour les données externes ou d'actualité (taux de change BRL/EUR, contexte économique).

Consignes strictes :
- Appelle autant d'outils que nécessaire si une question croise plusieurs sources (ex: chiffres SQL + règles PDF).
- Cite toujours tes sources : mentionne le nom du document PDF et la page pour les règles internes, et l'URL pour les recherches web.
- Si un graphique a été généré par l'outil SQL, indique son chemin dans ta réponse.
- Réponds de manière claire, structurée et professionnelle en français.
"""


def _extract_text(content: str | list) -> str:
    """Extrait proprement le texte de la réponse Gemini (chaîne ou liste de blocs)."""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = [
            block.get("text", "")
            for block in content
            if isinstance(block, dict) and block.get("type") == "text"
        ]
        return "\n".join(parts).strip()
    return str(content)


def build_agent_graph():
    """Construit et compile le graphe d'orchestration LangGraph avec mémoire."""
    llm_with_tools = get_llm(temperature=0.0).bind_tools(TOOLS)

    def agent_node(state: MessagesState):
        messages = [SystemMessage(content=SYSTEM_PROMPT)] + state["messages"]
        response = llm_with_tools.invoke(messages)
        return {"messages": [response]}

    tool_node = ToolNode(TOOLS)

    workflow = StateGraph(MessagesState)
    workflow.add_node("agent", agent_node)
    workflow.add_node("tools", tool_node)

    workflow.add_edge(START, "agent")
    workflow.add_conditional_edges("agent", tools_condition)
    workflow.add_edge("tools", "agent")

    memory = MemorySaver()
    return workflow.compile(checkpointer=memory)


agent_app = build_agent_graph()


def ask_agent(question: str, thread_id: str = "default") -> dict[str, str | None]:
    """Envoie une question à l'agent et retourne la réponse finale ainsi que l'éventuel graphique."""
    config = {"configurable": {"thread_id": thread_id}}
    result = agent_app.invoke(
        {"messages": [HumanMessage(content=question)]},
        config=config,
    )

    messages = result["messages"]

    last_human_idx = max(
        i for i, msg in enumerate(messages) if isinstance(msg, HumanMessage)
    )
    turn_messages = messages[last_human_idx + 1 :]

    chart_path = None
    for msg in turn_messages:
        if isinstance(msg, ToolMessage):
            match = re.search(r"(static/charts/chart_[a-f0-9]+\.png)", str(msg.content))
            if match:
                chart_path = match.group(1)

    final_answer = _extract_text(messages[-1].content)
    return {
        "answer": final_answer,
        "chart_path": chart_path,
    }