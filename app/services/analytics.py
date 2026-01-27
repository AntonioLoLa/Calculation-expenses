from __future__ import annotations
import pandas as pd
import numpy as np
from app.services.bank_config import get_bank_config


TEXTS = {
    "es": {
        "main_msg": "La mayor parte del gasto fue en {category}.",
        "no_data": "No hay suficientes datos para analizar los gastos.",
        "anomaly": "Gasto inusual de {amount} € en {category}",
        "concentration": "El {percent}% de tu gasto se concentra en '{category}'. Podrías revisar si es posible reducirlo.",
    },
    "en": {
        "main_msg": "Most of your spending was on {category}.",
        "no_data": "There is not enough data to analyze expenses.",
        "anomaly": "Unusual expense of {amount} € in {category}",
        "concentration": "{percent}% of your spending is concentrated in '{category}'. You may want to review if you can reduce it.",
    },
}


def categorize(description: str, category_rules: dict) -> str:
    """Categorize a transaction based on its description and the provided rules."""
    d = description.lower()
    for cat, keys in category_rules.items():
        if any(k in d for k in keys):
            return cat
    return "other"


def _is_income(description: str, income_keywords: list) -> bool:
    """
    Determine if a transaction is an income based on keywords.
    """
    desc_lower = description.lower()
    return any(keyword in desc_lower for keyword in income_keywords)


def analyze(df: pd.DataFrame, lang: str = "es", bank: str = "caixabank") -> dict:
    t = TEXTS.get(lang, TEXTS["es"])
    df = df.copy()
    
    # Get bank configuration
    bank_config = get_bank_config(bank)
    income_keywords = bank_config["income_keywords"]
    category_rules = bank_config["categories"]

    if not pd.api.types.is_datetime64_any_dtype(df["date"]):
        df["date"] = pd.to_datetime(df["date"], dayfirst=True, errors="coerce")

    
    # Split expenses / incomes
    # Use keyword-based detection in addition to sign
    df["is_income"] = df["description"].apply(lambda x: _is_income(x, income_keywords))
    
    incomes = df[df["is_income"]].copy()
    expenses = df[~df["is_income"] & (df["amount"] < 0)].copy()
    
    # Handle cases where income keywords exist but amount is negative (should not happen after parsing)
    misclassified_incomes = df[df["is_income"] & (df["amount"] < 0)].copy()
    if not misclassified_incomes.empty:
        incomes = pd.concat([incomes, misclassified_incomes], ignore_index=True)
        expenses = expenses[~expenses.index.isin(misclassified_incomes.index)]

    expenses["amount_abs"] = -expenses["amount"]
    incomes["amount_abs"] = incomes["amount"].abs()

    expenses["category"] = expenses["description"].apply(lambda x: categorize(x, category_rules))
    expenses["month"] = expenses["date"].dt.to_period("M").astype(str)
    incomes["month"] = incomes["date"].dt.to_period("M").astype(str)


    
    # Totals    
    total_expenses = float(expenses["amount_abs"].sum())
    total_incomes = float(incomes["amount_abs"].sum())
    balance = total_incomes - total_expenses

    
    # Category breakdown (expenses only)
    cat = (
        expenses.groupby("category")["amount_abs"]
        .sum()
        .sort_values(ascending=False)
        .reset_index()
    )

    cat["share"] = cat["amount_abs"] / total_expenses if total_expenses else 0

    category_breakdown = [
        {
            "category": r["category"],
            "amount": round(float(r["amount_abs"]), 2),
            "share": round(float(r["share"]), 3),
        }
        for _, r in cat.iterrows()
    ]

    
    # Monthly breakdown (EXPENSES)
    monthly_expenses = (
        expenses.groupby("month")["amount_abs"]
        .sum()
        .to_dict()
    )

    
    # Monthly incomes
    monthly_incomes = (
        incomes.groupby("month")["amount_abs"]
        .sum()
        .to_dict()
    )

    
    # Monthly balance
    months = sorted(set(monthly_expenses) | set(monthly_incomes))

    monthly_balance = []
    for m in months:
        inc = monthly_incomes.get(m, 0.0)
        exp = monthly_expenses.get(m, 0.0)
        monthly_balance.append({
            "month": m,
            "incomes": round(inc, 2),
            "expenses": round(exp, 2),
            "balance": round(inc - exp, 2),
        })

    
    # Human summary
    main_cat = max(category_breakdown, key=lambda x: x["amount"], default=None)

    human_summary = {
        "total_spent": round(total_expenses, 2),
        "transactions": int(len(expenses)),
        "main_category": main_cat["category"] if main_cat else None,
        "main_category_share": f"{int(main_cat['share'] * 100)}%" if main_cat else None,
        "message": (
            t["main_msg"].format(category=main_cat["category"])
            if main_cat else t["no_data"]
        ),
    }

    # Anomalies (simple rule-based)
    anomalies = []

    if not expenses.empty:
        threshold = expenses["amount_abs"].mean() * 3
        big = expenses[expenses["amount_abs"] > threshold]

        for _, r in big.iterrows():
            anomalies.append(
                t["anomaly"].format(
                    amount=round(r['amount_abs'], 2),
                    category=r['category']
                )
            )

    # Recommendations (simple heuristics)
    recommendations = []

    if total_expenses > 0:
        main_cat = category_breakdown[0]["category"]
        share = category_breakdown[0]["share"]

        if share > 0.4:
            recommendations.append(
                t["concentration"].format(
                    percent=int(share * 100),
                    category=main_cat
                )
            )


    return {
        "totals": {
            "total_spend": round(total_expenses, 2),
            "total_incomes": round(total_incomes, 2),
            "balance": round(balance, 2),
            "avg_transaction": round(expenses["amount_abs"].mean(), 2) if len(expenses) else 0,
            "median_transaction": round(expenses["amount_abs"].median(), 2) if len(expenses) else 0,
        },
        "category_breakdown": category_breakdown,
        "monthly_balance": monthly_balance,
        "human_summary": human_summary,
        "anomalies": anomalies,
        "recommendations": recommendations,
        "df_enriched": expenses,
    }
