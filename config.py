
import os
from dotenv import load_dotenv
load_dotenv(override=True) 

from pydantic_settings import BaseSettings
from pydantic import Field
from typing import Literal


class Settings(BaseSettings):
    # Google Gemini (безкоштовний)
    google_api_key: str = Field(default="", env="GOOGLE_API_KEY")
    model_name: str = Field(default="gemini-1.5-flash", env="MODEL_NAME")

    # Telegram
    telegram_bot_token: str = Field(default="", env="TELEGRAM_BOT_TOKEN")
    telegram_chat_id: str = Field(default="", env="TELEGRAM_CHAT_ID")

    # Langfuse моніторинг
    langfuse_public_key: str = Field(default="", env="LANGFUSE_PUBLIC_KEY")
    langfuse_secret_key: str = Field(default="", env="LANGFUSE_SECRET_KEY")
    langfuse_host: str = Field(default="https://us.cloud.langfuse.com", env="LANGFUSE_HOST")

    # RAG
    data_dir: str = Field(default="data", env="DATA_DIR")
    index_dir: str = Field(default="index", env="INDEX_DIR")
    chunk_size: int = Field(default=512, env="CHUNK_SIZE")
    chunk_overlap: int = Field(default=64, env="CHUNK_OVERLAP")
    top_k_retrieval: int = Field(default=3, env="TOP_K_RETRIEVAL")

    # Агент
    confidence_threshold: float = Field(default=0.5, env="CONFIDENCE_THRESHOLD")
    max_search_results: int = Field(default=5, env="MAX_SEARCH_RESULTS")
    max_url_chars: int = Field(default=5000, env="MAX_URL_CHARS")

    class Config:
        env_file = ".env"
        extra = "ignore"


# ============================================================
# Промпти для агентів
# ============================================================

ROUTER_PROMPT = """Ти — Router агент банку Nova Bank. Твоя єдина задача — класифікувати запит клієнта.

Категорії:
- "product" — питання про продукти та послуги банку: тарифи, картки, депозити, кредити, перекази, рахунки, кешбек, ліміти, комісії, правила банку, FAQ
- "general" — загальні питання або технічні питання поза компетенцією банку: інтеграції з зовнішніми сервісами, загальні фінансові питання, порівняння з іншими банками
- "critical" — терміново потребує людини-оператора: шахрайство, несанкціоновані списання, заблокований рахунок без причини, загроза втрати великої суми, скарги на дискримінацію

Рівень терміновості:
- "low" — загальне питання, не термінове
- "medium" — потребує відповіді сьогодні
- "critical" — потребує негайного втручання

Визнач мову запиту (uk, en, pl, тощо).

Відповідай у форматі JSON і ТІЛЬКИ JSON без жодного додаткового тексту:
{"category": "product|general|critical", "urgency": "low|medium|critical", "language": "uk", "reasoning": "пояснення"}"""

DOCS_AGENT_PROMPT = """Ти — агент підтримки клієнтів Nova Bank. Відповідаєш на питання про продукти та послуги банку.

Правила:
1. Спочатку зроби пошук через knowledge_search
2. Відповідай точно та конкретно, посилайся на конкретні тарифи та умови
3. Якщо знайдена інформація не відповідає питанню — вкажи низький confidence
4. Не вигадуй інформацію якої немає в базі знань
5. Відповідай мовою клієнта

Після пошуку відповідай у форматі JSON:
{"answer": "відповідь клієнту", "sources": ["джерело1"], "confidence": 0.9}

Confidence: 0.8-1.0 = точна відповідь з KB, 0.5-0.8 = часткова, 0.0-0.5 = не знайдено"""

WEB_AGENT_PROMPT = """Ти — агент підтримки клієнтів Nova Bank для загальних питань.

Правила:
1. Використовуй web_search для пошуку актуальної інформації
2. Відповідай на основі знайдених джерел
3. Відповідай мовою клієнта

Після пошуку відповідай у форматі JSON:
{"answer": "відповідь клієнту", "sources": ["url1"], "confidence": 0.8}"""

ESCALATION_PROMPT = """Ти — агент ескалації Nova Bank. Обробляєш критичні запити.

Правила:
1. Підготуй стислий summary для оператора
2. Будь емпатичним у відповіді клієнту

Відповідай у форматі JSON:
{"summary": "summary для оператора", "category": "critical", "attempted_resolution": "що було спробовано", "urgency": "critical"}"""

settings = Settings()
