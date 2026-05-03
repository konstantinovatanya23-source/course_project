from langfuse import Langfuse
import os
from dotenv import load_dotenv

load_dotenv()

langfuse = Langfuse(
    public_key=os.getenv("LANGFUSE_PUBLIC_KEY"),
    secret_key=os.getenv("LANGFUSE_SECRET_KEY"),
    host=os.getenv("LANGFUSE_HOST"),
)

print("Testing Langfuse connection...")
result = langfuse.auth_check()
print(f"✅ Connection successful: {result}")

# Створюємо тестовий trace
langfuse.trace(name="test-trace", input="Hello", output="World")
langfuse.flush()
print("✅ Test trace sent!")