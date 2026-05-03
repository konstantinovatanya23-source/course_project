import os
from dotenv import load_dotenv
from langfuse import Langfuse

# 1. Примусове завантаження .env
load_dotenv(override=True)

# 2. Діагностика зчитування
pub_key = os.getenv("LANGFUSE_PUBLIC_KEY")
secret_key = os.getenv("LANGFUSE_SECRET_KEY")
host = os.getenv("LANGFUSE_BASE_URL")

print("--- Діагностика ключів ---")
print(f"Public Key завантажено: {'Так' if pub_key else 'НІ (Пусто)'}")
print(f"Secret Key завантажено: {'Так' if secret_key else 'НІ (Пусто)'}")
print(f"Host: {host}")

# 3. Спроба підключення
try:
    langfuse = Langfuse(
        public_key=pub_key,
        secret_key=secret_key,
        host=host
    )
    
    # Спробуємо відправити "порожню" подію для тесту
    langfuse.trace(name="Test connection")
    langfuse.flush()
    print("\n✅ Успіх! Дані відправлені в Langfuse.")
    print("Перевірте вкладку Traces в браузері.")
except Exception as e:
    print(f"\n❌ Помилка підключення: {e}")