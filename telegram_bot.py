"""
Nova Bank — Telegram Bot для клієнтів.
Клієнт пише в Telegram → система обробляє → відповідь в Telegram.
Запуск: python telegram_bot.py
"""
import logging
import asyncio
from telegram import Update
from telegram.ext import Application, MessageHandler, CommandHandler, filters, ContextTypes
from graph import process_request
from config import settings

# Логування
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)
logger = logging.getLogger(__name__)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Команда /start — привітання."""
    await update.message.reply_text(
        "👋 Вітаємо в Nova Bank!\n\n"
        "Я — ваш віртуальний помічник. Задайте будь-яке питання:\n"
        "• 💳 Тарифи та картки\n"
        "• 💰 Депозити та кредити\n"
        "• 🔐 Безпека рахунку\n"
        "• 🌐 Інтеграції та API\n\n"
        "Для екстрених ситуацій: 📞 0800-100-200"
    )


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обробляє повідомлення клієнта."""
    customer_message = update.message.text
    user_id = str(update.effective_user.id)
    username = update.effective_user.username or "клієнт"

    logger.info(f"Повідомлення від {username}: {customer_message[:50]}")

    # Показуємо що обробляємо
    await update.message.reply_text("⏳ Обробляю ваш запит...")

    try:
        # Обробляємо через нашу мультиагентну систему
        result = process_request(customer_message, session_id=user_id)

        answer = result["answer"]
        cls = result.get("classification", {})
        category = cls.get("category", "")

        # Додаємо емодзі залежно від маршруту
        if category == "critical":
            prefix = "🚨 "
        elif category == "product":
            prefix = "📋 "
        else:
            prefix = "🌐 "

        await update.message.reply_text(f"{prefix}{answer}")

    except Exception as e:
        logger.error(f"Помилка: {e}")
        await update.message.reply_text(
            "Вибачте, сталася технічна помилка. "
            "Будь ласка, зв'яжіться з нами: 📞 0800-100-200"
        )


def main():
    """Запускає Telegram бота."""
    if not settings.telegram_bot_token:
        print("❌ TELEGRAM_BOT_TOKEN не встановлено в .env")
        return

    print("="*50)
    print("🤖 Nova Bank Telegram Bot")
    print("="*50)
    print(f"✅ Модель: {settings.model_name}")
    print("🚀 Бот запущено! Натисни Ctrl+C щоб зупинити.\n")

    app = Application.builder().token(settings.telegram_bot_token).build()

    # Реєструємо обробники
    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

    # Запускаємо бота
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
