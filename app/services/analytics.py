from __future__ import annotations

import pandas as pd

from app.services.bank_config import get_bank_config
from app.services.keywords import categorize, contains_any

#: How many times above the mean an expense must be to count as an anomaly.
ANOMALY_FACTOR = 3
#: Share of total spending in a single category that triggers a recommendation.
CONCENTRATION_THRESHOLD = 0.4

TEXTS = {
    "es": {
        "main_msg": "La mayor parte del gasto fue en {category}.",
        "no_data": "No hay suficientes datos para analizar los gastos.",
        "anomaly": "Gasto inusual de {amount} € en {category}",
        "concentration": (
            "El {percent}% de tu gasto se concentra en '{category}'. "
            "Podrías revisar si es posible reducirlo."
        ),
    },
    "en": {
        "main_msg": "Most of your spending was on {category}.",
        "no_data": "There is not enough data to analyze expenses.",
        "anomaly": "Unusual expense of {amount} € in {category}",
        "concentration": (
            "{percent}% of your spending is concentrated in '{category}'. "
            "You may want to review if you can reduce it."
        ),
    },
}


def analyze(df: pd.DataFrame, lang: str = "es", bank: str = "caixabank") -> dict:
    """Turn a normalized transactions DataFrame into totals, breakdowns and insights."""
    t = TEXTS.get(lang, TEXTS["es"])
    config = get_bank_config(bank)

    df = df.copy()
    df["description"] = df["description"].astype(str)
    if not pd.api.types.is_datetime64_any_dtype(df["date"]):
        df["date"] = pd.to_datetime(df["date"], dayfirst=True, errors="coerce")

    # Split incomes vs. expenses. Sign was already normalized by the parser, so
    # keyword-flagged rows are incomes and the rest of the negatives are expenses.
    is_income = contains_any(df["description"], config["income_keywords"])
    incomes = df[is_income].copy()
    expenses = df[~is_income & (df["amount"] < 0)].copy()

    expenses["amount_abs"] = expenses["amount"].abs()
    incomes["amount_abs"] = incomes["amount"].abs()
    expenses["category"] = categorize(expenses["description"], config["categories"])
    expenses["month"] = expenses["date"].dt.to_period("M").astype(str)
    incomes["month"] = incomes["date"].dt.to_period("M").astype(str)

    total_expenses = float(expenses["amount_abs"].sum())
    total_incomes = float(incomes["amount_abs"].sum())

    category_breakdown = _category_breakdown(expenses, total_expenses)
    monthly_balance = _monthly_balance(incomes, expenses)
    human_summary = _human_summary(category_breakdown, total_expenses, len(expenses), t)
    anomalies = _anomalies(expenses, t)
    recommendations = _recommendations(category_breakdown, total_expenses, t)

    has_expenses = len(expenses) > 0
    avg_tx = round(float(expenses["amount_abs"].mean()), 2) if has_expenses else 0.0
    median_tx = round(float(expenses["amount_abs"].median()), 2) if has_expenses else 0.0

    return {
        "totals": {
            "total_spend": round(total_expenses, 2),
            "total_incomes": round(total_incomes, 2),
            "balance": round(total_incomes - total_expenses, 2),
            "avg_transaction": avg_tx,
            "median_transaction": median_tx,
        },
        "category_breakdown": category_breakdown,
        "monthly_balance": monthly_balance,
        "human_summary": human_summary,
        "anomalies": anomalies,
        "recommendations": recommendations,
        "df_enriched": expenses,
    }


def _category_breakdown(expenses: pd.DataFrame, total: float) -> list[dict]:
    if expenses.empty:
        return []
    grouped = (
        expenses.groupby("category")["amount_abs"]
        .sum()
        .sort_values(ascending=False)
    )
    return [
        {
            "category": category,
            "amount": round(float(amount), 2),
            "share": round(float(amount / total), 3) if total else 0.0,
        }
        for category, amount in grouped.items()
    ]


def _sum_by_month(df: pd.DataFrame) -> pd.Series:
    if df.empty:
        return pd.Series(dtype=float)
    return df.groupby("month")["amount_abs"].sum()


def _monthly_balance(incomes: pd.DataFrame, expenses: pd.DataFrame) -> list[dict]:
    monthly_incomes = _sum_by_month(incomes)
    monthly_expenses = _sum_by_month(expenses)

    months = sorted(set(monthly_incomes.index) | set(monthly_expenses.index))
    result = []
    for month in months:
        inc = float(monthly_incomes.get(month, 0.0))
        exp = float(monthly_expenses.get(month, 0.0))
        result.append({
            "month": month,
            "incomes": round(inc, 2),
            "expenses": round(exp, 2),
            "balance": round(inc - exp, 2),
        })
    return result


def _human_summary(breakdown: list[dict], total: float, tx_count: int, t: dict) -> dict:
    main = breakdown[0] if breakdown else None
    return {
        "total_spent": round(total, 2),
        "transactions": tx_count,
        "main_category": main["category"] if main else None,
        "main_category_share": f"{int(main['share'] * 100)}%" if main else None,
        "message": t["main_msg"].format(category=main["category"]) if main else t["no_data"],
    }


def _anomalies(expenses: pd.DataFrame, t: dict) -> list[str]:
    if expenses.empty:
        return []
    threshold = expenses["amount_abs"].mean() * ANOMALY_FACTOR
    big = expenses[expenses["amount_abs"] > threshold]
    return [
        t["anomaly"].format(amount=round(float(row["amount_abs"]), 2), category=row["category"])
        for _, row in big.iterrows()
    ]


def _recommendations(breakdown: list[dict], total: float, t: dict) -> list[str]:
    if total <= 0 or not breakdown:
        return []
    top = breakdown[0]
    if top["share"] > CONCENTRATION_THRESHOLD:
        message = t["concentration"].format(
            percent=int(top["share"] * 100), category=top["category"],
        )
        return [message]
    return []
