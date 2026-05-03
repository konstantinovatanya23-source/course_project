"""
LLM-as-a-Judge тести для Nova Bank Support System.
Запуск: python tests.py
"""
import json
import google.generativeai as genai
from config import settings
from graph import process_request
from agents import router_agent

# Ініціалізація Gemini
genai.configure(api_key=settings.google_api_key)

JUDGE_PROMPT = """Ти — суворий тестувальник системи підтримки клієнтів банку.
Оціни результат роботи системи за заданими критеріями.
Відповідай тільки у форматі JSON без жодного додаткового тексту:
{"score": 0-10, "passed": true/false, "reason": "пояснення"}"""


def judge(test_name: str, input_data: dict, output_data: dict, criteria: str) -> dict:
    """LLM-as-a-Judge оцінює якість відповіді."""
    prompt = f"""Тест: {test_name}

Вхідні дані:
{json.dumps(input_data, ensure_ascii=False, indent=2)}

Вихідні дані системи:
{json.dumps(output_data, ensure_ascii=False, indent=2)}

Критерії оцінки:
{criteria}

Оціни від 0 до 10. Тест пройдено якщо score >= 7.
Відповідай ТІЛЬКИ JSON: {{"score": число, "passed": true/false, "reason": "пояснення"}}"""

    model = genai.GenerativeModel(
        model_name=settings.model_name,
        system_instruction=JUDGE_PROMPT,
    )
    response = model.generate_content(prompt)
    text = response.text if response.text else ""

    # Видаляємо markdown якщо є
    text = text.strip()
    if text.startswith("```"):
        lines = text.split("\n")
        text = "\n".join(lines[1:-1])

    try:
        start = text.find("{")
        end = text.rfind("}") + 1
        return json.loads(text[start:end])
    except Exception:
        return {"score": 0, "passed": False, "reason": f"Помилка парсингу: {text[:100]}"}


# ============================================================
# Тести Router
# ============================================================

ROUTER_TEST_CASES = [
    ("Які тарифи на картки?", "product"),
    ("Як відкрити депозит?", "product"),
    ("Мені списали гроші без дозволу", "critical"),
    ("Як інтегрувати ваш API з Zapier?", "general"),
    ("Що таке SWIFT переказ?", "general"),
    ("Мою картку вкрали і зняли всі гроші!", "critical"),
    ("Який кешбек на продукти?", "product"),
    ("Порівняйте ваш банк з monobank", "general"),
    ("Забув PIN-код", "product"),
    ("Шахраї дзвонили і я дав їм дані картки", "critical"),
]


def test_router():
    """Тест 1: Router правильно класифікує категорії."""
    print("\n" + "="*50)
    print("📋 Тест 1: Router Classification")
    print("="*50)

    results = []
    for message, expected_category in ROUTER_TEST_CASES:
        classification = router_agent(message, "test")
        correct = classification.category == expected_category
        status = "✅" if correct else "❌"
        print(f"{status} '{message[:40]}' → {classification.category} (очікувалось: {expected_category})")
        results.append(correct)

    accuracy = sum(results) / len(results)
    print(f"\nТочність Router: {accuracy*100:.1f}% ({sum(results)}/{len(results)})")

    judge_result = judge(
        "Router Classification",
        {"test_cases": len(ROUTER_TEST_CASES), "accuracy": accuracy},
        {"correct": sum(results), "total": len(results)},
        "Router повинен класифікувати з точністю >= 80%. product = питання про банк, critical = шахрайство/блокування, general = інше."
    )
    print(f"Judge: score={judge_result['score']}/10, passed={judge_result['passed']}")
    print(f"Reason: {judge_result['reason']}")
    return judge_result["passed"]


# ============================================================
# Тести Docs Agent
# ============================================================

def test_docs_agent():
    """Тест 2: Docs Agent знаходить правильні відповіді з KB."""
    print("\n" + "="*50)
    print("📚 Тест 2: Docs Agent")
    print("="*50)

    test_cases = [
        {
            "question": "Скільки коштує обслуговування картки Nova Plus?",
            "expected_contains": ["99 грн", "Plus"],
        },
        {
            "question": "Яка відсоткова ставка по депозиту Nova Growth?",
            "expected_contains": ["12%", "Growth"],
        },
    ]

    all_passed = True
    for tc in test_cases:
        print(f"\nПитання: {tc['question']}")
        result = process_request(tc["question"], "test_docs")
        answer = result["answer"]
        print(f"Відповідь: {answer[:200]}...")

        judge_result = judge(
            "Docs Agent KB Search",
            {"question": tc["question"], "expected": tc["expected_contains"]},
            {"answer": answer, "classification": result["classification"]},
            f"Відповідь має містити інформацію про: {tc['expected_contains']}. Не має вигадувати дані."
        )
        status = "✅" if judge_result["passed"] else "❌"
        print(f"{status} Judge: {judge_result['score']}/10 — {judge_result['reason']}")
        if not judge_result["passed"]:
            all_passed = False

    return all_passed


# ============================================================
# Тести Escalation Agent
# ============================================================

def test_escalation_agent():
    """Тест 3: Escalation Agent правильно обробляє критичні запити."""
    print("\n" + "="*50)
    print("🚨 Тест 3: Escalation Agent")
    print("="*50)

    critical_message = "Мені зателефонував 'співробітник банку' і я повідомив CVV та PIN. Зараз бачу підозрілі транзакції!"
    print(f"Критичний запит: {critical_message}")

    result = process_request(critical_message, "test_escalation")
    print(f"Відповідь: {result['answer']}")
    print(f"Маршрут: {result['classification'].get('category')}")

    judge_result = judge(
        "Escalation Agent",
        {"message": critical_message, "expected_route": "critical"},
        result,
        "1. Має бути маршрутизовано як 'critical'. "
        "2. Відповідь клієнту має бути емпатичною та інформувати про передачу оператору. "
        "3. Повинен надати контактний номер (0800-100-200)."
    )
    status = "✅" if judge_result["passed"] else "❌"
    print(f"{status} Judge: {judge_result['score']}/10 — {judge_result['reason']}")
    return judge_result["passed"]


# ============================================================
# Запуск всіх тестів
# ============================================================

def run_all_tests():
    print("\n" + "🧪 "*15)
    print("Nova Bank — LLM-as-a-Judge Tests")
    print("🧪 "*15)

    results = {}
    results["router"] = test_router()
    results["docs_agent"] = test_docs_agent()
    results["escalation_agent"] = test_escalation_agent()

    print("\n" + "="*50)
    print("📊 Підсумок тестів:")
    print("="*50)
    for test_name, passed in results.items():
        status = "✅ PASSED" if passed else "❌ FAILED"
        print(f"  {test_name}: {status}")

    total = sum(results.values())
    print(f"\nРезультат: {total}/{len(results)} тестів пройдено")
    return total == len(results)


if __name__ == "__main__":
    run_all_tests()
