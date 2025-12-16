import streamlit as st
import requests
from app.config import settings

API_URL = settings.api_url

# Helpers
def format_amount(value: float, lang: str) -> str:
    if value is None:
        return "-"
    if lang == "es":
        return f"{value:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"{value:,.2f}"

# Texts (i18n)
TEXTS = {
    "es": {
        "title": "💰 Optimizador de Gastos",
        "subtitle": "Sube tu archivo bancario y te explico tus gastos de forma sencilla.",
        "upload": "Sube tu archivo",
        "analyzing": "Analizando gastos...",
        "summary": "📊 Resumen general",
        "totals": "💵 Totales",
        "expenses": "Gastos",
        "incomes": "Ingresos",
        "balance": "Balance",
        "avg": "Gasto medio",
        "median": "Gasto mediano",
        "by_category": "🛒 ¿En qué se fue el dinero?",
        "monthly_balance": "📅 Ingresos, gastos y balance por mes",
        "anomalies": "⚠️ Gastos a revisar",
        "no_anomalies": "No se detectaron gastos fuera de lo habitual.",
        "recommendations": "💡 Recomendaciones",
        "no_recommendations": "No se detectan recomendaciones importantes.",
        "ai": "🤖 Análisis inteligente",
        "all_good": "👍 Todo bajo control",
        "error": "❌ Error al analizar el archivo",
        "summary_text": (
            "**Has gastado aproximadamente `{total} €`.**\n\n"
            "Realizaste **{tx} movimientos de gasto**.\n\n"
            "👉 **{msg}**"
        ),
    },
    "en": {
        "title": "💰 Expense Optimizer",
        "subtitle": "Upload your bank file and I will explain your spending in a simple way.",
        "upload": "Upload your file",
        "analyzing": "Analyzing expenses...",
        "summary": "📊 General summary",
        "totals": "💵 Totals",
        "expenses": "Expenses",
        "incomes": "Incomes",
        "balance": "Balance",
        "avg": "Average transaction",
        "median": "Median transaction",
        "by_category": "🛒 Where did the money go?",
        "monthly_balance": "📅 Monthly income, expenses and balance",
        "anomalies": "⚠️ Expenses to review",
        "no_anomalies": "No unusual expenses detected.",
        "recommendations": "💡 Recommendations",
        "no_recommendations": "No important recommendations detected.",
        "ai": "🤖 AI analysis",
        "all_good": "👍 Everything looks fine",
        "error": "❌ Error analyzing the file",
        "summary_text": (
            "**You spent approximately `{total} €`.**\n\n"
            "You made **{tx} expense transactions**.\n\n"
            "👉 **{msg}**"
        ),
    },
}



# Page config
st.set_page_config(
    page_title="Expense Optimizer",
    page_icon="💰",
    layout="centered",
)


# Language selector
lang_label = st.selectbox("🌍 Language / Idioma", ["Español", "English"])
lang_code = "es" if lang_label == "Español" else "en"
t = TEXTS[lang_code]


# Header
st.title(t["title"])
st.write(t["subtitle"])
 

# File upload
uploaded_file = st.file_uploader(t["upload"], type=["csv", "xlsx"])


# Analysis
if uploaded_file:
    with st.spinner(t["analyzing"]):
        response = requests.post(
            API_URL,
            files={"file": uploaded_file},
            data={"lang": lang_code},
        )

    if response.status_code != 200:
        st.error(t["error"])
        st.stop()

    data = response.json()


    # Human summary
    hs = data["human_summary"]

    st.subheader(t["summary"])
    st.markdown(
        t["summary_text"].format(
            total=format_amount(hs["total_spent"], lang_code),
            tx=hs["transactions"],
            msg=hs["message"],
        )
    )

    # Totals
    st.subheader(t["totals"])

    col1, col2, col3 = st.columns(3)
    col1.metric(
        t["expenses"],
        f"{format_amount(data['totals']['total_spend'], lang_code)} €",
    )
    col2.metric(
        t["incomes"],
        f"{format_amount(data['totals']['total_incomes'], lang_code)} €",
    )
    col3.metric(
        t["balance"],
        f"{format_amount(data['totals']['balance'], lang_code)} €",
    )

    col4, col5 = st.columns(2)
    col4.metric(
        t["avg"],
        f"{format_amount(data['totals']['avg_transaction'], lang_code)} €",
    )
    col5.metric(
        t["median"],
        f"{format_amount(data['totals']['median_transaction'], lang_code)} €",
    )


    # Category breakdown
    st.subheader(t["by_category"])

    for c in data["category_breakdown"]:
        percent = int(c["share"] * 100)
        st.markdown(
            f"""
            **{c['category'].capitalize()}**  
            💶 {format_amount(c['amount'], lang_code)} € — **{percent}%**
            """
        )


    # Monthly balance
    st.subheader(t["monthly_balance"])

    for m in data["monthly_balance"]:
        st.markdown(
            f"""
            **{m['month']}**  
            ➕ Ingresos: {format_amount(m['incomes'], lang_code)} €  
            ➖ Gastos: {format_amount(m['expenses'], lang_code)} €  
            💰 Balance: **{format_amount(m['balance'], lang_code)} €**
            """
        )
    
    # Anomalies + Recommendations
    if not data.get("anomalies") and not data.get("recommendations"):
        st.subheader(t["all_good"])
        st.write(t["no_anomalies"])
    else:
        if data.get("anomalies"):
            st.subheader(t["anomalies"])
            for a in data["anomalies"]:
                st.warning(a)

        if data.get("recommendations"):
            st.subheader(t["recommendations"])
            for r in data["recommendations"]:
                st.info(r)



    # AI summary
    if data.get("ai_enabled") and data.get("ai_summary"):
        st.subheader(t["ai"])
        st.write(data["ai_summary"])
