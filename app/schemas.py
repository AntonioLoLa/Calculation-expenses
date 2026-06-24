from typing import Any

from pydantic import BaseModel


class HumanSummary(BaseModel):
    total_spent: float
    transactions: int
    main_category: str | None
    main_category_share: str | None
    message: str


class MonthlyBalance(BaseModel):
    month: str
    incomes: float
    expenses: float
    balance: float


class AnalyzeResponse(BaseModel):
    file_hash: str
    rows: int

    totals: dict[str, Any]
    category_breakdown: list[dict[str, Any]]
    monthly_balance: list[MonthlyBalance]

    human_summary: HumanSummary
    anomalies: list[str] = []
    recommendations: list[str] = []

    ai_summary: str | None = None
    ai_enabled: bool
