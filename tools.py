"""
Інструменти для всіх агентів Nova Bank.
"""
import os
import pickle
import httpx
from datetime import datetime
from pathlib import Path
from ddgs import DDGS
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_community.vectorstores import FAISS
from config import settings

# ============================================================
# RAG — Knowledge Search (для Docs Agent)
# ============================================================

_vectorstore = None

def _get_vectorstore():
    global _vectorstore
    if _vectorstore is None:
        embeddings = HuggingFaceEmbeddings(
            model_name="sentence-transformers/all-MiniLM-L6-v2",
            model_kwargs={"device": "cpu"},
            encode_kwargs={"normalize_embeddings": True},
        )
        _vectorstore = FAISS.load_local(
            settings.index_dir,
            embeddings,
            allow_dangerous_deserialization=True,
        )
    return _vectorstore


def knowledge_search(query: str) -> str:
    """Пошук у базі знань Nova Bank."""
    try:
        vs = _get_vectorstore()
        results = vs.similarity_search_with_score(query, k=settings.top_k_retrieval)
        if not results:
            return "Інформація не знайдена в базі знань."

        output = [f"Знайдено {len(results)} результатів:\n"]
        for i, (doc, score) in enumerate(results, 1):
            source = doc.metadata.get("source_file", "невідомо")
            relevance = 1 - min(score, 1)
            output.append(f"[{i}] Джерело: {source} (релевантність: {relevance:.2f})")
            output.append(doc.page_content[:600])
            output.append("")
        return "\n".join(output)
    except Exception as e:
        return f"Помилка пошуку в KB: {str(e)}"


# ============================================================
# Web Search (для Web Search Agent)
# ============================================================

def web_search(query: str) -> str:
    """Пошук в інтернеті через DuckDuckGo."""
    try:
        results = DDGS().text(query, max_results=settings.max_search_results)
        if not results:
            return "Нічого не знайдено."

        formatted = []
        for i, r in enumerate(results, 1):
            title = r.get("title", "")
            url = r.get("href", "")
            # Truncation щоб не переповнити контекст
            body = r.get("body", "")[:300]
            formatted.append(f"{i}. {title}\n   URL: {url}\n   {body}")

        return "\n\n".join(formatted)
    except Exception as e:
        return f"Помилка пошуку: {str(e)}"


# ============================================================
# Telegram Notification (для Escalation Agent)
# ============================================================

def send_telegram_notification(message: str) -> str:
    """Надсилає сповіщення оператору в Telegram."""
    if not settings.telegram_bot_token or not settings.telegram_chat_id:
        return "⚠️ Telegram не налаштований (відсутні TELEGRAM_BOT_TOKEN або TELEGRAM_CHAT_ID)"

    try:
        url = f"https://api.telegram.org/bot{settings.telegram_bot_token}/sendMessage"
        payload = {
            "chat_id": settings.telegram_chat_id,
            "text": message,
            "parse_mode": "HTML",
        }
        response = httpx.post(url, json=payload, timeout=10)
        response.raise_for_status()
        return "✅ Сповіщення надіслано оператору в Telegram"
    except httpx.HTTPError as e:
        return f"❌ Помилка надсилання в Telegram: {str(e)}"
    except Exception as e:
        return f"❌ Помилка: {str(e)}"


# ============================================================
# File System — Save Escalation Report (для Escalation Agent)
# ============================================================

def save_escalation_report(summary: str, category: str,
                            customer_message: str, attempted_resolution: str,
                            urgency: str = "medium") -> str:
    """Зберігає escalation report як файл для аудит-трейлу."""
    try:
        reports_dir = "escalation_reports"
        os.makedirs(reports_dir, exist_ok=True)

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"escalation_{timestamp}_{urgency}.md"
        filepath = os.path.join(reports_dir, filename)

        content = f"""# Escalation Report
**Час:** {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
**Категорія:** {category}
**Терміновість:** {urgency}

## Повідомлення клієнта
{customer_message}

## Summary для оператора
{summary}

## Спроби автоматичного вирішення
{attempted_resolution}
"""
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(content)

        return f"✅ Звіт збережено: {os.path.abspath(filepath)}"
    except Exception as e:
        return f"❌ Помилка збереження звіту: {str(e)}"
