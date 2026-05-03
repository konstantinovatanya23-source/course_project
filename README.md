# 🏦 Nova Bank — Система підтримки клієнтів

Мультиагентна система для автоматичної обробки запитів клієнтів банку. Router класифікує запит і направляє до спеціалізованого агента: Docs Agent відповідає з внутрішньої бази знань, Web Search Agent шукає в інтернеті, Escalation Agent ескалює критичні запити оператору через Telegram.

---

## 🏗️ Архітектура

```
                        ┌─────────────────────────────────────┐
                        │           LangGraph StateGraph        │
                        │                                       │
  👤 Клієнт             │   ┌─────────┐                        │
  (Telegram / Terminal) │   │  START  │                        │
         │              │   └────┬────┘                        │
         │              │        │                             │
         ▼              │   ┌────▼────────┐                   │
  повідомлення ─────────┼──►│   ROUTER    │ ClassificationOutput│
                        │   │  (Gemini)   │ category + urgency  │
                        │   └────┬────────┘                   │
                        │        │                             │
                        │   ┌────▼──────────────────────┐     │
                        │   │    Conditional Edge        │     │
                        │   └────┬──────────┬───────────┘     │
                        │        │          │          │       │
                        │   "product"  "general"  "critical"  │
                        │        │          │          │       │
                        │   ┌────▼───┐ ┌───▼────┐ ┌──▼─────┐ │
                        │   │ DOCS   │ │  WEB   │ │ESCALAT.│ │
                        │   │ AGENT  │ │ SEARCH │ │ AGENT  │ │
                        │   │  RAG   │ │  DDG   │ │Telegram│ │
                        │   └────┬───┘ └───┬────┘ └──┬─────┘ │
                        │        │          │         │       │
                        │   confidence  confidence    │       │
                        │   check       check         │       │
                        │        │          │         │       │
                        │   ┌────▼──────────▼─────────▼─────┐ │
                        │   │         FORMAT ANSWER          │ │
                        │   └────────────────┬───────────────┘ │
                        │                    │                  │
                        │               ┌────▼────┐            │
                        │               │   END   │            │
                        │               └─────────┘            │
                        └──────────────────────────────────────┘
```

### Агенти

| Агент | Роль | Інструменти |
|-------|------|-------------|
| **Router** | Класифікує запит за категорією та терміновістю | LLM structured output |
| **Docs Agent** | Відповідає на питання про продукти банку | RAG (FAISS + HuggingFace) |
| **Web Search Agent** | Шукає відповіді на загальні питання | DuckDuckGo Search |
| **Escalation Agent** | Обробляє критичні запити | Telegram API + File System |

### Маршрутизація

- `product` → Docs Agent (тарифи, картки, депозити, FAQ)
- `general` → Web Search Agent (інтеграції, зовнішні сервіси)
- `critical` → Escalation Agent (шахрайство, блокування)
- confidence < 0.5 → Escalation Agent (fallback)

---

## 🚀 Інструкція запуску

### 1. Клонування репозиторію

```bash
git clone https://github.com/YOUR_USERNAME/course_project.git
cd course_project
```

### 2. Встановлення залежностей

```bash
pip install -r requirements.txt
```

### 3. Налаштування .env

Скопіюй `.env.example` в `.env`:
```bash
copy .env.example .env
```

Заповни `.env`:
```env
# Google Gemini (безкоштовний — aistudio.google.com)
GOOGLE_API_KEY=AIza...

# Telegram бот (@BotFather)
TELEGRAM_BOT_TOKEN=...
TELEGRAM_CHAT_ID=...

# Langfuse моніторинг (us.cloud.langfuse.com)
LANGFUSE_PUBLIC_KEY=pk-lf-...
LANGFUSE_SECRET_KEY=sk-lf-...
LANGFUSE_HOST=https://us.cloud.langfuse.com
```

### 4. Індексування бази знань

```bash
# Скопіюй документи в папку data/
copy faq.md data\
copy policies.md data\
copy tariffs.md data\

# Створи FAISS індекс
python ingest.py
```

### 5. Запуск

**Термінал (для тестування):**
```bash
python main.py
```

**Telegram бот (для клієнтів):**
```bash
python telegram_bot.py
```

**Тести LLM-as-a-Judge:**
```bash
python tests.py
```

---

## 💬 Приклади використання

### Запит про продукт (→ Docs Agent)
```
👤 Клієнт: Які тарифи на картку Nova Plus?
🤖 Nova Bank: Картка Nova Plus має щомісячне обслуговування 99 грн.
              Включає: безкоштовні перекази між рахунками, кешбек 1.5%...
```

### Загальне питання (→ Web Search Agent)
```
👤 Клієнт: Як інтегрувати ваш API з Zapier?
🌐 Nova Bank: Для інтеграції з Zapier використовуйте Nova Bank API...
              Джерела: docs.novabank.ua/api
```

### Критичний запит (→ Escalation Agent)
```
👤 Клієнт: Мені зателефонував "співробітник банку" і я дав CVV картки!
🚨 Nova Bank: Ваш запит передано оператору Nova Bank.
              Наш фахівець зв'яжеться з вами найближчим часом.
              Якщо ситуація критична — телефонуйте 0800-100-200
```

### Fallback ескалація (confidence < 0.5)
```
👤 Клієнт: Чому мені заблокували рахунок без попередження?
⚠️  Confidence 0.10 < 0.5 → Escalation
🚨 Nova Bank: Ваш запит передано оператору...
```

---

## 📁 Структура проекту

```
course_project/
├── agents.py          # 4 агенти (Router, Docs, Web, Escalation)
├── graph.py           # LangGraph StateGraph
├── tools.py           # Інструменти (RAG, Web Search, Telegram, File)
├── models.py          # Pydantic моделі (ClassificationOutput тощо)
├── config.py          # Налаштування та промпти
├── main.py            # Запуск через термінал
├── telegram_bot.py    # Telegram бот для клієнтів
├── ingest.py          # Індексування бази знань
├── tests.py           # LLM-as-a-Judge тести
├── data/              # База знань (faq.md, tariffs.md, policies.md)
├── index/             # FAISS векторний індекс
├── escalation_reports/ # Звіти про ескалації
├── .env               # API ключі (не комітити!)
├── .env.example       # Приклад .env
└── requirements.txt   # Залежності
```

---

## 🧪 Тести (LLM-as-a-Judge)

Система тестується через `tests.py`:

| Тест | Що перевіряється | Критерій |
|------|-----------------|----------|
| Router Classification | Правильна класифікація 10 запитів | Точність ≥ 80% |
| Docs Agent | Відповідь з бази знань без галюцинацій | Score ≥ 7/10 |
| Escalation Agent | Емпатична відповідь + контакт оператора | Score ≥ 7/10 |

---

## 📊 Моніторинг (Langfuse)

Кожен запит логується в Langfuse з:
- Деревом викликів (Router → Agent → Tools)
- Input/output кожного агента
- Metadata: category, urgency, confidence, session_id

Dashboard: [us.cloud.langfuse.com](https://us.cloud.langfuse.com)

---

## 🛠️ Технології

- **LLM:** Google Gemini 2.5 Flash
- **Orchestration:** LangGraph (StateGraph)
- **RAG:** FAISS + HuggingFace Embeddings
- **Web Search:** DuckDuckGo (ddgs)
- **Monitoring:** Langfuse
- **Notifications:** Telegram Bot API
- **Language:** Python 3.11
