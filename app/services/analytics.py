from __future__ import annotations
import pandas as pd
import numpy as np



# Categorization rules
CATEGORY_RULES = [
    ("rent", ["rent", "alquiler", "hipoteca"]),
    ("groceries", ["supermarket", "grocery", "mercadona", "lidl", "carrefour", "aldi"]),
    ("transport", ["uber", "cabify", "metro", "bus", "renfe", "gasolina", "repsol", "shell"]),
    ("restaurants", ["restaurant", "bar", "cafe", "glovo", "just eat", "deliveroo"]),
    ("subscriptions", ["netflix", "spotify", "prime", "hbo", "icloud", "apple.com"]),
    ("utilities", ["electric", "luz", "agua", "gas", "internet", "telefon"]),
    ("health", ["pharmacy", "farmacia", "doctor", "dentist", "seguro"]),
]

INCOME_KEYWORDS = [
    "bizum recibido",
    "nomina",
    "ingreso",
    "salary",
    "ingreso cajero",
]


TEXTS = {
    "es": {
        "main_msg": "La mayor parte del gasto fue en {category}.",
        "no_data": "No hay suficientes datos para analizar los gastos.",
    },
    "en": {
        "main_msg": "Most of your spending was on {category}.",
        "no_data": "There is not enough data to analyze expenses.",
    },
}


def categorize(description: str) -> str:
    d = description.lower()
    for cat, keys in CATEGORY_RULES:
        if any(k in d for k in keys):
            return cat
    return "other"


def analyze(df: pd.DataFrame, lang: str = "es") -> dict:
    t = TEXTS.get(lang, TEXTS["es"])
    df = df.copy()

    if not pd.api.types.is_datetime64_any_dtype(df["date"]):
        df["date"] = pd.to_datetime(df["date"], dayfirst=True, errors="coerce")

    
    # Split expenses / incomes    
    expenses = df[df["amount"] < 0].copy()
    incomes = df[df["amount"] > 0].copy()

    expenses["amount_abs"] = -expenses["amount"]
    incomes["amount_abs"] = incomes["amount"]

    expenses["category"] = expenses["description"].apply(categorize)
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
                f"Gasto inusual de {round(r['amount_abs'], 2)} € en {r['category']}"
            )

    # Recommendations (simple heuristics)
    recommendations = []

    if total_expenses > 0:
        main_cat = category_breakdown[0]["category"]
        share = category_breakdown[0]["share"]

        if share > 0.4:
            recommendations.append(
                f"El {int(share * 100)}% de tu gasto se concentra en '{main_cat}'. "
                "Podrías revisar si es posible reducirlo."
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
