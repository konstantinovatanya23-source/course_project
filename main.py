"""
Nova Bank — Customer Support System
Запуск: python main.py
"""
import sys
import uuid
from pathlib import Path
from config import settings
from graph import process_request


def check_setup():
    """Перевіряє налаштування перед запуском."""
    errors = []
    if not settings.google_api_key:
        errors.append("❌ GOOGLE_API_KEY не встановлено")
    if not Path(settings.index_dir).exists():
        errors.append("❌ Індекс не знайдено — запусти: python ingest.py")

    warnings = []
    if not settings.telegram_bot_token:
        warnings.append("⚠️  TELEGRAM_BOT_TOKEN не встановлено (ескалації не надсилатимуться)")
    if not settings.langfuse_public_key:
        warnings.append("⚠️  LANGFUSE_PUBLIC_KEY не встановлено (моніторинг вимкнено)")

    if errors:
        print("\n".join(errors))
        sys.exit(1)

    for w in warnings:
        print(w)


def main():
    print("=" * 60)
    print("🏦 Nova Bank — Система підтримки клієнтів")
    print("   Model: Google Gemini | Monitoring: Langfuse")
    print("=" * 60)

    check_setup()

    print(f"✅ Модель: {settings.model_name}")
    print(f"✅ Поріг впевненості: {settings.confidence_threshold}")
    print("\nВведіть запит клієнта. Команди: 'вихід' — завершити\n")
    print("-" * 60)

    session_id = str(uuid.uuid4())[:8]

    while True:
        try:
            user_input = input("\n👤 Клієнт: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nДо побачення!")
            break

        if not user_input:
            continue
        if user_input.lower() in ("вихід", "exit", "quit"):
            print("До побачення!")
            break

        try:
            result = process_request(user_input, session_id)

            print(f"\n{'='*50}")
            print(f"🤖 Nova Bank Support:")
            print(result["answer"])

            cls = result.get("classification", {})
            if cls:
                print(f"\n[Маршрут: {cls.get('category')} | Терміновість: {cls.get('urgency')}]")

        except Exception as e:
            print(f"\n❌ Помилка: {e}")
            import traceback
            traceback.print_exc()


if __name__ == "__main__":
    main()
