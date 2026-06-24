"""Streamlit front-end for the Expense Optimizer API.

Decoupled from the backend package: it only talks to the REST API over HTTP,
so it can run locally or in Docker without importing application code.
"""

import os

import altair as alt
import pandas as pd
import requests
import streamlit as st

# --------------------------------------------------------------------------- #
# Configuration
# --------------------------------------------------------------------------- #
GREEN, RED, BLUE, SLATE = "#16a34a", "#dc2626", "#2563eb", "#64748b"


def resolve_api_base() -> str:
    """Pick a reachable API base URL (handles Docker-internal vs. local runs)."""
    raw = os.getenv("API_URL", "").strip().rstrip("/")
    if raw.endswith("/analyze"):
        raw = raw[: -len("/analyze")]

    candidates = [c for c in (raw, "http://localhost:8000") if c]
    for url in candidates:
        try:
            requests.get(f"{url}/health", timeout=1.5)
            return url
        except requests.RequestException:
            continue
    return candidates[0] if candidates else "http://localhost:8000"


API_BASE = resolve_api_base()

# --------------------------------------------------------------------------- #
# i18n
# --------------------------------------------------------------------------- #
TEXTS = {
    "es": {
        "title": "Expense Optimizer",
        "subtitle": "Sube tu extracto bancario y descubre a dónde va tu dinero.",
        "controls": "Configuración",
        "language": "Idioma",
        "bank": "Banco",
        "upload": "Extracto bancario (CSV o XLSX)",
        "empty": "Sube un archivo para empezar. Puedes probar con `data/expenses_sample.csv`.",
        "analyzing": "Analizando tus gastos…",
        "error": "No se pudo analizar el archivo. Revisa el formato e inténtalo de nuevo.",
        "expenses": "Gastos",
        "incomes": "Ingresos",
        "balance": "Balance",
        "avg": "Gasto medio",
        "median": "Gasto mediano",
        "tx": "Movimientos",
        "by_category": "¿En qué se va el dinero?",
        "category": "Categoría",
        "amount": "Importe",
        "share": "Peso",
        "monthly": "Evolución mensual",
        "month": "Mes",
        "anomalies": "Gastos a revisar",
        "recommendations": "Recomendaciones",
        "all_good": "Todo bajo control: no se detectaron gastos fuera de lo habitual.",
        "ai": "Análisis con IA",
        "summary": "Has gastado **{total} €** en **{tx}** movimientos. {msg}",
    },
    "en": {
        "title": "Expense Optimizer",
        "subtitle": "Upload your bank statement and see where your money goes.",
        "controls": "Settings",
        "language": "Language",
        "bank": "Bank",
        "upload": "Bank statement (CSV or XLSX)",
        "empty": "Upload a file to get started. You can try `data/expenses_sample.csv`.",
        "analyzing": "Analyzing your spending…",
        "error": "Could not analyze the file. Check the format and try again.",
        "expenses": "Expenses",
        "incomes": "Income",
        "balance": "Balance",
        "avg": "Avg. expense",
        "median": "Median expense",
        "tx": "Transactions",
        "by_category": "Where does the money go?",
        "category": "Category",
        "amount": "Amount",
        "share": "Share",
        "monthly": "Monthly evolution",
        "month": "Month",
        "anomalies": "Expenses to review",
        "recommendations": "Recommendations",
        "all_good": "All under control: no unusual expenses detected.",
        "ai": "AI analysis",
        "summary": "You spent **{total} €** across **{tx}** transactions. {msg}",
    },
}

CATEGORY_LABELS = {
    "es": {
        "rent": "🏠 Alquiler", "groceries": "🛒 Supermercado", "transport": "🚗 Transporte",
        "restaurants": "🍽️ Restaurantes", "subscriptions": "📺 Suscripciones",
        "utilities": "💡 Suministros", "health": "🏥 Salud", "shopping": "🛍️ Compras",
        "entertainment": "🎭 Ocio", "services": "💇 Servicios", "clothing": "👕 Ropa",
        "other": "📦 Otros",
    },
    "en": {
        "rent": "🏠 Rent", "groceries": "🛒 Groceries", "transport": "🚗 Transport",
        "restaurants": "🍽️ Restaurants", "subscriptions": "📺 Subscriptions",
        "utilities": "💡 Utilities", "health": "🏥 Health", "shopping": "🛍️ Shopping",
        "entertainment": "🎭 Entertainment", "services": "💇 Services", "clothing": "👕 Clothing",
        "other": "📦 Other",
    },
}


def cat_label(category: str, lang: str) -> str:
    return CATEGORY_LABELS[lang].get(category, category.capitalize())


def fmt(value: float | None, lang: str) -> str:
    """Format a number with locale-aware thousands/decimal separators."""
    if value is None:
        return "—"
    formatted = f"{value:,.2f}"
    if lang == "es":
        formatted = formatted.replace(",", "X").replace(".", ",").replace("X", ".")
    return formatted


# --------------------------------------------------------------------------- #
# API calls
# --------------------------------------------------------------------------- #
@st.cache_data(ttl=300)
def fetch_banks(lang: str) -> dict[str, str]:
    """Return a {display_name: key} mapping, falling back to a sane default."""
    fallback = {"CaixaBank": "caixabank", "Genérico" if lang == "es" else "Generic": "generic"}
    try:
        resp = requests.get(f"{API_BASE}/banks", timeout=3)
        resp.raise_for_status()
        return {b["name"]: b["key"] for b in resp.json()["banks"]} or fallback
    except (requests.RequestException, KeyError, ValueError):
        return fallback


def analyze_file(file, lang: str, bank: str) -> dict | None:
    try:
        resp = requests.post(
            f"{API_BASE}/analyze",
            files={"file": (file.name, file.getvalue())},
            data={"lang": lang, "bank": bank},
            timeout=60,
        )
        resp.raise_for_status()
        return resp.json()
    except requests.RequestException:
        return None


# --------------------------------------------------------------------------- #
# Charts
# --------------------------------------------------------------------------- #
def category_chart(breakdown: list[dict], lang: str, t: dict) -> alt.Chart:
    df = pd.DataFrame(breakdown)
    df["label"] = df["category"].map(lambda c: cat_label(c, lang))
    df["pct"] = (df["share"] * 100).round(1)
    return (
        alt.Chart(df)
        .mark_bar(cornerRadiusEnd=4, color=BLUE)
        .encode(
            x=alt.X("amount:Q", title="€"),
            y=alt.Y("label:N", sort="-x", title=None),
            tooltip=[
                alt.Tooltip("label:N", title=t["category"]),
                alt.Tooltip("amount:Q", title=t["amount"], format=",.2f"),
                alt.Tooltip("pct:Q", title=t["share"], format=".1f"),
            ],
        )
        .properties(height=max(180, 38 * len(df)))
    )


def monthly_chart(monthly: list[dict], t: dict) -> alt.LayerChart:
    df = pd.DataFrame(monthly)
    long = df.melt(
        id_vars="month", value_vars=["incomes", "expenses"],
        var_name="type", value_name="value",
    ).replace({"incomes": t["incomes"], "expenses": t["expenses"]})

    bars = (
        alt.Chart(long)
        .mark_bar(cornerRadiusEnd=3)
        .encode(
            x=alt.X("month:N", title=None),
            xOffset="type:N",
            y=alt.Y("value:Q", title="€"),
            color=alt.Color(
                "type:N", title=None,
                scale=alt.Scale(domain=[t["incomes"], t["expenses"]], range=[GREEN, RED]),
            ),
            tooltip=[
                alt.Tooltip("month:N", title=t["month"]),
                alt.Tooltip("type:N", title=""),
                alt.Tooltip("value:Q", title="€", format=",.2f"),
            ],
        )
    )
    balance = (
        alt.Chart(df)
        .mark_line(point=True, color=SLATE, strokeDash=[4, 3])
        .encode(
            x="month:N",
            y="balance:Q",
            tooltip=[
                alt.Tooltip("month:N", title=t["month"]),
                alt.Tooltip("balance:Q", title=t["balance"], format=",.2f"),
            ],
        )
    )
    return (bars + balance).properties(height=320)


# --------------------------------------------------------------------------- #
# Rendering
# --------------------------------------------------------------------------- #
def render_results(data: dict, lang: str, t: dict) -> None:
    totals = data["totals"]
    hs = data["human_summary"]

    summary = t["summary"].format(
        total=fmt(hs["total_spent"], lang), tx=hs["transactions"], msg=hs["message"],
    )
    st.markdown(f"#### {summary}")

    c1, c2, c3 = st.columns(3)
    c1.metric(t["expenses"], f"{fmt(totals['total_spend'], lang)} €")
    c2.metric(t["incomes"], f"{fmt(totals['total_incomes'], lang)} €")
    c3.metric(t["balance"], f"{fmt(totals['balance'], lang)} €",
              delta=f"{fmt(totals['balance'], lang)} €", delta_color="normal")

    c4, c5, c6 = st.columns(3)
    c4.metric(t["avg"], f"{fmt(totals['avg_transaction'], lang)} €")
    c5.metric(t["median"], f"{fmt(totals['median_transaction'], lang)} €")
    c6.metric(t["tx"], hs["transactions"])

    st.divider()

    left, right = st.columns([3, 2])
    with left:
        st.subheader(t["by_category"])
        if data["category_breakdown"]:
            chart = category_chart(data["category_breakdown"], lang, t)
            st.altair_chart(chart, use_container_width=True)
    with right:
        st.subheader(" ")
        rows = [
            {t["category"]: cat_label(c["category"], lang),
             t["amount"]: f"{fmt(c['amount'], lang)} €",
             t["share"]: f"{int(c['share'] * 100)}%"}
            for c in data["category_breakdown"]
        ]
        if rows:
            st.dataframe(pd.DataFrame(rows), hide_index=True, use_container_width=True)

    st.subheader(t["monthly"])
    if data["monthly_balance"]:
        st.altair_chart(monthly_chart(data["monthly_balance"], t), use_container_width=True)

    anomalies = data.get("anomalies") or []
    recommendations = data.get("recommendations") or []
    if anomalies or recommendations:
        col_a, col_r = st.columns(2)
        with col_a:
            if anomalies:
                st.subheader(t["anomalies"])
                for a in anomalies:
                    st.warning(a)
        with col_r:
            if recommendations:
                st.subheader(t["recommendations"])
                for r in recommendations:
                    st.info(r)
    else:
        st.success(t["all_good"])

    if data.get("ai_enabled") and data.get("ai_summary"):
        st.subheader(t["ai"])
        st.write(data["ai_summary"])


# --------------------------------------------------------------------------- #
# App
# --------------------------------------------------------------------------- #
st.set_page_config(page_title="Expense Optimizer", page_icon="💰", layout="wide")

st.markdown(
    """
    <style>
      #MainMenu, footer {visibility: hidden;}
      .block-container {padding-top: 2.5rem; max-width: 1100px;}
      [data-testid="stMetric"] {
          background: #f8fafc; border: 1px solid #e2e8f0;
          border-radius: 12px; padding: 14px 18px;
      }
      [data-testid="stMetricLabel"] {color: #64748b;}
      h1 {font-weight: 800; letter-spacing: -0.02em;}
    </style>
    """,
    unsafe_allow_html=True,
)

with st.sidebar:
    st.header("⚙️ " + TEXTS["es"]["controls"] + " / " + TEXTS["en"]["controls"])
    lang_label = st.radio("🌍 Idioma / Language", ["Español", "English"], horizontal=True)
    lang = "es" if lang_label == "Español" else "en"
    t = TEXTS[lang]

    banks = fetch_banks(lang)
    bank_name = st.selectbox("🏦 " + t["bank"], list(banks.keys()))
    bank = banks[bank_name]

    uploaded = st.file_uploader("📄 " + t["upload"], type=["csv", "xlsx"])

st.title("💰 " + t["title"])
st.caption(t["subtitle"])

if not uploaded:
    st.info(t["empty"])
else:
    with st.spinner(t["analyzing"]):
        result = analyze_file(uploaded, lang, bank)
    if result is None:
        st.error(t["error"])
    else:
        render_results(result, lang, t)
