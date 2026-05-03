"""
LangGraph StateGraph — Router як центральний хаб з conditional edges.
"""
import uuid
from typing import TypedDict, Optional
from langgraph.graph import StateGraph, START, END
from langfuse.decorators import observe, langfuse_context

from models import ClassificationOutput, DocsResponse, WebSearchResponse, EscalationOutput
from agents import router_agent, docs_agent, web_search_agent, escalation_agent
from config import settings


# ============================================================
# State — спільний стан між агентами
# ============================================================

class SupportState(TypedDict):
    customer_message: str
    session_id: str
    classification: Optional[ClassificationOutput]
    docs_response: Optional[DocsResponse]
    web_response: Optional[WebSearchResponse]
    escalation_output: Optional[EscalationOutput]
    final_answer: str
    route: str


# ============================================================
# Вузли графа
# ============================================================

def router_node(state: SupportState) -> SupportState:
    """Вузол Router."""
    print(f"\n{'='*50}")
    print(f"🔀 Router аналізує запит...")
    classification = router_agent(state["customer_message"], state["session_id"])
    print(f"   Категорія: {classification.category} | Терміновість: {classification.urgency}")
    print(f"   Мова: {classification.language} | Пояснення: {classification.reasoning}")
    return {**state, "classification": classification, "route": classification.category}


def docs_node(state: SupportState) -> SupportState:
    """Вузол Docs Agent."""
    print(f"\n📚 Docs Agent шукає в базі знань...")
    response = docs_agent(state["customer_message"], state["classification"], state["session_id"])
    print(f"   Впевненість: {response.confidence:.2f}")
    return {**state, "docs_response": response}


def web_search_node(state: SupportState) -> SupportState:
    """Вузол Web Search Agent."""
    print(f"\n🌐 Web Search Agent шукає в інтернеті...")
    response = web_search_agent(state["customer_message"], state["classification"], state["session_id"])
    print(f"   Впевненість: {response.confidence:.2f}")
    return {**state, "web_response": response}


def escalation_node(state: SupportState) -> SupportState:
    """Вузол Escalation Agent."""
    print(f"\n🚨 Escalation Agent обробляє критичний запит...")

    # Збираємо попередню відповідь (якщо була спроба автоматичного вирішення)
    previous = ""
    if state.get("docs_response"):
        previous = state["docs_response"].answer
    elif state.get("web_response"):
        previous = state["web_response"].answer

    result = escalation_agent(
        state["customer_message"],
        state["classification"],
        state["session_id"],
        previous_response=previous,
    )
    return {**state, "escalation_output": result}


def format_answer_node(state: SupportState) -> SupportState:
    """Формує фінальну відповідь клієнту."""
    threshold = settings.confidence_threshold

    if state.get("escalation_output"):
        answer = (
            "Ваш запит передано оператору Nova Bank. "
            "Наш фахівець зв'яжеться з вами найближчим часом. "
            "Якщо ситуація критична — телефонуйте 0800-100-200 (безкоштовно, цілодобово)."
        )
    elif state.get("docs_response") and state["docs_response"].confidence >= threshold:
        resp = state["docs_response"]
        sources_text = f"\n\n_Джерела: {', '.join(resp.sources)}_" if resp.sources else ""
        answer = resp.answer + sources_text
    elif state.get("web_response") and state["web_response"].confidence >= threshold:
        resp = state["web_response"]
        sources_text = f"\n\n_Джерела: {', '.join(resp.sources[:3])}_" if resp.sources else ""
        answer = resp.answer + sources_text
    else:
        answer = (
            "Вибачте, я не можу надати точну відповідь на ваше запитання. "
            "Будь ласка, зверніться до підтримки: 0800-100-200 або support@novabank.ua"
        )

    return {**state, "final_answer": answer}


# ============================================================
# Conditional edges — логіка маршрутизації
# ============================================================

def route_after_router(state: SupportState) -> str:
    """Маршрут після Router."""
    return state["classification"].category


def route_after_docs(state: SupportState) -> str:
    """Fallback до Escalation якщо confidence низький."""
    if state["docs_response"].confidence < settings.confidence_threshold:
        print(f"   ⚠️  Confidence {state['docs_response'].confidence:.2f} < {settings.confidence_threshold} → Escalation")
        return "escalation"
    return "format"


def route_after_web(state: SupportState) -> str:
    """Fallback до Escalation якщо confidence низький."""
    if state["web_response"].confidence < settings.confidence_threshold:
        print(f"   ⚠️  Confidence {state['web_response'].confidence:.2f} < {settings.confidence_threshold} → Escalation")
        return "escalation"
    return "format"


# ============================================================
# Побудова графа
# ============================================================

def build_graph():
    graph = StateGraph(SupportState)

    # Додаємо вузли
    graph.add_node("router", router_node)
    graph.add_node("docs", docs_node)
    graph.add_node("web_search", web_search_node)
    graph.add_node("escalation", escalation_node)
    graph.add_node("format_answer", format_answer_node)

    # Початок → Router
    graph.add_edge(START, "router")

    # Router → conditional edges
    graph.add_conditional_edges(
        "router",
        route_after_router,
        {
            "product": "docs",
            "general": "web_search",
            "critical": "escalation",
        }
    )

    # Docs → conditional (fallback до escalation)
    graph.add_conditional_edges(
        "docs",
        route_after_docs,
        {"escalation": "escalation", "format": "format_answer"}
    )

    # Web → conditional (fallback до escalation)
    graph.add_conditional_edges(
        "web_search",
        route_after_web,
        {"escalation": "escalation", "format": "format_answer"}
    )

    # Escalation → format → END
    graph.add_edge("escalation", "format_answer")
    graph.add_edge("format_answer", END)

    return graph.compile()


# Глобальний екземпляр графа
support_graph = build_graph()


@observe(name="support_pipeline")
def process_request(customer_message: str, session_id: str = None) -> dict:
    """Основна функція обробки запиту клієнта."""
    if not session_id:
        session_id = str(uuid.uuid4())[:8]

    langfuse_context.update_current_observation(
        metadata={"session_id": session_id},
        input=customer_message,
    )

    initial_state = SupportState(
        customer_message=customer_message,
        session_id=session_id,
        classification=None,
        docs_response=None,
        web_response=None,
        escalation_output=None,
        final_answer="",
        route="",
    )

    result = support_graph.invoke(initial_state)

    langfuse_context.update_current_observation(output=result["final_answer"])

    return {
        "answer": result["final_answer"],
        "classification": result["classification"].model_dump() if result["classification"] else {},
        "session_id": session_id,
    }
