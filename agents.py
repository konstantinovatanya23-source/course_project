"""
Чотири агенти Nova Bank з Google Gemini:
- RouterAgent: класифікує запит
- DocsAgent: відповідає з бази знань
- WebSearchAgent: шукає в інтернеті
- EscalationAgent: ескалює до оператора
"""
import json
import google.generativeai as genai
from langfuse import Langfuse
from langfuse.decorators import observe, langfuse_context

from config import settings, ROUTER_PROMPT, DOCS_AGENT_PROMPT, WEB_AGENT_PROMPT, ESCALATION_PROMPT
from models import ClassificationOutput, DocsResponse, WebSearchResponse, EscalationOutput
from tools import knowledge_search, web_search, send_telegram_notification, save_escalation_report

# Ініціалізація Gemini
genai.configure(api_key=settings.google_api_key)

# Ініціалізація Langfuse
langfuse = Langfuse(
    public_key=settings.langfuse_public_key,
    secret_key=settings.langfuse_secret_key,
    host=settings.langfuse_host,
)


def gemini_call(system: str, user_message: str) -> str:
    """Простий виклик Gemini — повертає текст відповіді."""
    model = genai.GenerativeModel(
        model_name=settings.model_name,
        system_instruction=system,
    )
    response = model.generate_content(user_message)
    return response.text if response.text else ""


def parse_json_response(text: str) -> dict:
    """Парсить JSON з відповіді Gemini."""
    # Видаляємо markdown якщо є
    text = text.strip()
    if text.startswith("```"):
        lines = text.split("\n")
        text = "\n".join(lines[1:-1])
    try:
        return json.loads(text)
    except Exception:
        # Шукаємо JSON в тексті
        start = text.find("{")
        end = text.rfind("}") + 1
        if start != -1 and end > start:
            try:
                return json.loads(text[start:end])
            except Exception:
                pass
    return {}


# ============================================================
# Router Agent
# ============================================================

@observe(name="router_agent")
def router_agent(customer_message: str, session_id: str) -> ClassificationOutput:
    """Класифікує запит клієнта."""
    langfuse_context.update_current_observation(
        input=customer_message,
        metadata={"agent": "router", "session_id": session_id}
    )

    text = gemini_call(ROUTER_PROMPT, customer_message)
    data = parse_json_response(text)

    result = ClassificationOutput(
        category=data.get("category", "general"),
        urgency=data.get("urgency", "low"),
        language=data.get("language", "uk"),
        reasoning=data.get("reasoning", ""),
    )

    langfuse_context.update_current_observation(
        output=result.model_dump(),
        metadata={
            "category": result.category,
            "urgency": result.urgency,
        }
    )
    return result


# ============================================================
# Docs Agent
# ============================================================

@observe(name="docs_agent")
def docs_agent(customer_message: str, classification: ClassificationOutput, session_id: str) -> DocsResponse:
    """Відповідає на питання з бази знань."""
    langfuse_context.update_current_observation(
        input=customer_message,
        metadata={"agent": "docs", "session_id": session_id, "category": classification.category}
    )

    # Крок 1: шукаємо в базі знань
    print(f"\n🔧 Tool call: knowledge_search(query=\"{customer_message}\")")
    kb_result = knowledge_search(customer_message)
    print(f"📎 Result: {kb_result[:150]}...")

    # Крок 2: формуємо відповідь з контекстом
    prompt_with_context = f"""Знайдено в базі знань:
{kb_result}

Запит клієнта: {customer_message}

Дай відповідь на основі знайденої інформації у форматі JSON."""

    text = gemini_call(DOCS_AGENT_PROMPT, prompt_with_context)
    data = parse_json_response(text)

    result = DocsResponse(
        answer=data.get("answer", "Вибачте, не вдалося знайти відповідь у базі знань."),
        sources=data.get("sources", []),
        confidence=float(data.get("confidence", 0.5)),
    )

    langfuse_context.update_current_observation(
        output=result.model_dump(),
        metadata={"confidence": result.confidence}
    )
    return result


# ============================================================
# Web Search Agent
# ============================================================

@observe(name="web_search_agent")
def web_search_agent(customer_message: str, classification: ClassificationOutput, session_id: str) -> WebSearchResponse:
    """Шукає відповідь в інтернеті."""
    langfuse_context.update_current_observation(
        input=customer_message,
        metadata={"agent": "web_search", "session_id": session_id}
    )

    # Крок 1: пошук в інтернеті
    print(f"\n🔧 Tool call: web_search(query=\"{customer_message}\")")
    search_result = web_search(customer_message)
    print(f"📎 Result: {search_result[:150]}...")

    # Крок 2: формуємо відповідь
    prompt_with_context = f"""Результати пошуку:
{search_result}

Запит клієнта: {customer_message}

Дай відповідь на основі знайденої інформації у форматі JSON."""

    text = gemini_call(WEB_AGENT_PROMPT, prompt_with_context)
    data = parse_json_response(text)

    result = WebSearchResponse(
        answer=data.get("answer", "Не вдалося знайти відповідь."),
        sources=data.get("sources", []),
        confidence=float(data.get("confidence", 0.5)),
    )

    langfuse_context.update_current_observation(
        output=result.model_dump(),
        metadata={"confidence": result.confidence}
    )
    return result


# ============================================================
# Escalation Agent
# ============================================================

@observe(name="escalation_agent")
def escalation_agent(customer_message: str, classification: ClassificationOutput,
                     session_id: str, previous_response: str = "") -> EscalationOutput:
    """Ескалює запит до оператора."""
    langfuse_context.update_current_observation(
        input=customer_message,
        metadata={"agent": "escalation", "session_id": session_id, "urgency": classification.urgency}
    )

    context = f"Запит клієнта: {customer_message}"
    if previous_response:
        context += f"\n\nПопередня спроба відповіді: {previous_response}"

    text = gemini_call(ESCALATION_PROMPT, context)
    data = parse_json_response(text)

    # Зберігаємо звіт
    print(f"\n🔧 Tool call: save_escalation_report(...)")
    report_result = save_escalation_report(
        summary=data.get("summary", "Запит потребує уваги оператора"),
        category=data.get("category", classification.category),
        customer_message=customer_message,
        attempted_resolution=data.get("attempted_resolution", previous_response or "Немає"),
        urgency=data.get("urgency", classification.urgency),
    )
    print(f"📎 Result: {report_result}")

    # Надсилаємо в Telegram
    telegram_msg = f"""🚨 ЕСКАЛАЦІЯ Nova Bank
Категорія: {classification.category} | Терміновість: {classification.urgency}
Запит: {customer_message[:200]}
Summary: {data.get('summary', '')[:300]}"""

    print(f"\n🔧 Tool call: send_telegram_notification(...)")
    telegram_result = send_telegram_notification(telegram_msg)
    print(f"📎 Result: {telegram_result}")

    result = EscalationOutput(
        summary=data.get("summary", "Запит потребує уваги оператора"),
        category=data.get("category", classification.category),
        customer_message=customer_message,
        attempted_resolution=data.get("attempted_resolution", ""),
        urgency=data.get("urgency", classification.urgency),
    )

    langfuse_context.update_current_observation(output=result.model_dump())
    return result
