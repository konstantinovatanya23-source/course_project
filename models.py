"""
Pydantic моделі для structured output контрактів між агентами.
"""
from pydantic import BaseModel, Field
from typing import Literal


class ClassificationOutput(BaseModel):
    """Вихід Router агента."""
    category: Literal["product", "general", "critical"] = Field(
        description="Категорія запиту: product=питання про банк, general=загальне, critical=терміново"
    )
    urgency: Literal["low", "medium", "critical"] = Field(
        description="Рівень терміновості запиту"
    )
    language: str = Field(
        description="Мова запиту клієнта (uk, en, pl тощо)",
        default="uk"
    )
    reasoning: str = Field(
        description="Коротке пояснення чому обрана ця категорія",
        default=""
    )


class DocsResponse(BaseModel):
    """Вихід Docs Agent."""
    answer: str = Field(description="Відповідь на запит клієнта")
    sources: list[str] = Field(
        description="Список джерел з бази знань",
        default_factory=list
    )
    confidence: float = Field(
        description="Впевненість у відповіді від 0.0 до 1.0",
        ge=0.0, le=1.0
    )


class WebSearchResponse(BaseModel):
    """Вихід Web Search Agent."""
    answer: str = Field(description="Відповідь на запит клієнта")
    sources: list[str] = Field(
        description="Список URL джерел",
        default_factory=list
    )
    confidence: float = Field(
        description="Впевненість у відповіді від 0.0 до 1.0",
        ge=0.0, le=1.0
    )


class EscalationOutput(BaseModel):
    """Вихід Escalation Agent."""
    summary: str = Field(description="Стислий опис проблеми для оператора")
    category: str = Field(description="Категорія ескалації")
    customer_message: str = Field(description="Оригінальне повідомлення клієнта")
    attempted_resolution: str = Field(
        description="Що було спробовано для вирішення до ескалації",
        default="Пряма ескалація без спроби автоматичного вирішення"
    )
    urgency: str = Field(description="Рівень терміновості", default="medium")
