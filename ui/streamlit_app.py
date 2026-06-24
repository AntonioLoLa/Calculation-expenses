"""Streamlit front-end for the Expense Optimizer API.

Talks to the REST API over HTTP only (no backend imports), so it runs locally
or in Docker independently. The visual layer is a custom design system injected
via CSS rather than Streamlit's defaults.
"""

import os

import altair as alt
import pandas as pd
import requests
import streamlit as st

# --------------------------------------------------------------------------- #
# Palette
# --------------------------------------------------------------------------- #
INK = "#0f172a"
MUTED = "#64748b"
LINE = "#e7e9ee"
PRIMARY = "#4f46e5"
INCOME = "#0e9f6e"
EXPENSE = "#e02424"


# --------------------------------------------------------------------------- #
# API connection
# --------------------------------------------------------------------------- #
def resolve_api_base() -> str:
    """Pick the first reachable API base URL across local and Docker setups."""
    env = os.getenv("API_URL", "").strip().rstrip("/")
    if env.endswith("/analyze"):
        env = env[: -len("/analyze")]

    candidates = [c for c in (env, "http://api:8000", "http://localhost:8000") if c]
    seen, ordered = set(), []
    for url in candidates:
        if url not in seen:
            seen.add(url)
            ordered.append(url)

    for url in ordered:
        try:
            requests.get(f"{url}/health", timeout=1.5)
            return url
        except requests.RequestException:
            continue
    return ordered[-1]


API_BASE = resolve_api_base()


@st.cache_data(ttl=300)
def fetch_banks(lang: str) -> dict[str, str]:
    fallback = {"CaixaBank": "caixabank", "Genérico" if lang == "es" else "Generic": "generic"}
    try:
        resp = requests.get(f"{API_BASE}/banks", timeout=3)
        resp.raise_for_status()
        return {b["name"]: b["key"] for b in resp.json()["banks"]} or fallback
    except (requests.RequestException, KeyError, ValueError):
        return fallback


def analyze_file(file, lang: str, bank: str) -> tuple[dict | None, str | None]:
    """Return (data, error_message). The error distinguishes connectivity from rejection."""
    try:
        resp = requests.post(
            f"{API_BASE}/analyze",
            files={"file": (file.name, file.getvalue())},
            data={"lang": lang, "bank": bank},
            timeout=60,
        )
    except requests.RequestException:
        return None, "connection"
    if resp.status_code == 200:
        return resp.json(), None
    try:
        return None, resp.json().get("detail") or f"HTTP {resp.status_code}"
    except ValueError:
        return None, f"HTTP {resp.status_code}"


# --------------------------------------------------------------------------- #
# i18n
# --------------------------------------------------------------------------- #
TEXTS = {
    "es": {
        "title": "Expense Optimizer",
        "subtitle": "Convierte tu extracto bancario en información clara sobre tus gastos.",
        "settings": "Ajustes",
        "language": "Idioma",
        "bank": "Banco",
        "upload": "Extracto bancario",
        "upload_help": "Archivo CSV o XLSX. Puedes probar con data/expenses_sample.csv.",
        "empty_title": "Sube un extracto para empezar",
        "empty_body": "Selecciona tu banco en el panel lateral y sube un archivo CSV o XLSX.",
        "analyzing": "Analizando tus gastos…",
        "err_connection": "No se puede conectar con la API en {base}. Asegúrate de que el backend está en marcha.",
        "err_format": "La API no pudo procesar el archivo: {detail}",
        "overview": "Resumen",
        "expenses": "Gastos",
        "incomes": "Ingresos",
        "balance": "Balance",
        "avg": "Gasto medio",
        "median": "Gasto mediano",
        "tx": "Movimientos",
        "by_category": "Distribución por categoría",
        "monthly": "Evolución mensual",
        "month": "Mes",
        "amount": "Importe",
        "anomalies": "Gastos a revisar",
        "recommendations": "Recomendaciones",
        "all_good": "Todo bajo control. No se detectaron gastos fuera de lo habitual.",
        "ai": "Análisis con IA",
        "summary": "Has gastado {total} € en {tx} movimientos. {msg}",
    },
    "en": {
        "title": "Expense Optimizer",
        "subtitle": "Turn your bank statement into clear insight about your spending.",
        "settings": "Settings",
        "language": "Language",
        "bank": "Bank",
        "upload": "Bank statement",
        "upload_help": "CSV or XLSX file. You can try data/expenses_sample.csv.",
        "empty_title": "Upload a statement to get started",
        "empty_body": "Pick your bank in the sidebar and upload a CSV or XLSX file.",
        "analyzing": "Analyzing your spending…",
        "err_connection": "Cannot reach the API at {base}. Make sure the backend is running.",
        "err_format": "The API could not process the file: {detail}",
        "overview": "Overview",
        "expenses": "Expenses",
        "incomes": "Income",
        "balance": "Balance",
        "avg": "Avg. expense",
        "median": "Median expense",
        "tx": "Transactions",
        "by_category": "Spending by category",
        "monthly": "Monthly evolution",
        "month": "Month",
        "amount": "Amount",
        "anomalies": "Expenses to review",
        "recommendations": "Recommendations",
        "all_good": "All under control. No unusual expenses detected.",
        "ai": "AI analysis",
        "summary": "You spent {total} € across {tx} transactions. {msg}",
    },
}

CATEGORY_LABELS = {
    "es": {
        "rent": "Alquiler", "groceries": "Supermercado", "transport": "Transporte",
        "restaurants": "Restaurantes", "subscriptions": "Suscripciones", "utilities": "Suministros",
        "health": "Salud", "shopping": "Compras", "entertainment": "Ocio",
        "services": "Servicios", "clothing": "Ropa", "other": "Otros",
    },
    "en": {
        "rent": "Rent", "groceries": "Groceries", "transport": "Transport",
        "restaurants": "Restaurants", "subscriptions": "Subscriptions", "utilities": "Utilities",
        "health": "Health", "shopping": "Shopping", "entertainment": "Entertainment",
        "services": "Services", "clothing": "Clothing", "other": "Other",
    },
}


def cat_label(category: str, lang: str) -> str:
    return CATEGORY_LABELS[lang].get(category, category.capitalize())


def fmt(value: float | None, lang: str) -> str:
    if value is None:
        return "—"
    formatted = f"{value:,.2f}"
    if lang == "es":
        formatted = formatted.replace(",", "X").replace(".", ",").replace("X", ".")
    return formatted


# --------------------------------------------------------------------------- #
# Styling
# --------------------------------------------------------------------------- #
def inject_css() -> None:
    st.markdown(
        """
        <style>
          @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&display=swap');
          html, body, [class*="css"], .stMarkdown, .stApp { font-family: 'Inter', sans-serif; }
          #MainMenu, footer, header { visibility: hidden; }
          .stApp { background: #ffffff; }
          .block-container { padding-top: 2rem; padding-bottom: 4rem; max-width: 1060px; }
          [data-testid="stSidebar"] { background: #f8fafc; border-right: 1px solid #e7e9ee; }
          [data-testid="stSidebar"] .block-container { padding-top: 1.5rem; }

          .eo-brand { display:flex; align-items:center; gap:12px; margin-bottom:2px; }
          .eo-logo { width:38px; height:38px; border-radius:10px; background:#4f46e5;
                     display:flex; align-items:center; justify-content:center; color:#fff;
                     font-weight:600; font-size:18px; letter-spacing:-0.5px; }
          .eo-title { font-size:26px; font-weight:600; color:#0f172a; letter-spacing:-0.5px; line-height:1.1; }
          .eo-sub { color:#64748b; font-size:15px; margin:6px 0 0; }

          .eo-eyebrow { text-transform:uppercase; letter-spacing:0.08em; font-size:12px;
                        font-weight:600; color:#94a3b8; margin:30px 0 12px; }

          .eo-grid { display:grid; grid-template-columns:repeat(auto-fit,minmax(150px,1fr)); gap:14px; }
          .eo-card { background:#fff; border:1px solid #e7e9ee; border-radius:14px; padding:16px 18px; }
          .eo-card .lab { font-size:12px; font-weight:600; text-transform:uppercase; letter-spacing:0.05em; color:#94a3b8; }
          .eo-card .val { font-size:24px; font-weight:600; color:#0f172a; margin-top:6px; letter-spacing:-0.5px; }
          .eo-card .val small { font-size:15px; font-weight:500; color:#94a3b8; margin-left:2px; }
          .eo-card.accent { border-top:3px solid var(--ac); }

          .eo-summary { background:#eef2ff; border:1px solid #e0e7ff; border-radius:14px;
                        padding:16px 20px; color:#3730a3; font-size:16px; line-height:1.5; }

          .eo-cat { display:flex; flex-direction:column; gap:14px; }
          .eo-cat .row .top { display:flex; justify-content:space-between; align-items:baseline; margin-bottom:6px; }
          .eo-cat .row .name { font-size:14px; font-weight:500; color:#0f172a; }
          .eo-cat .row .amt { font-size:14px; font-weight:600; color:#0f172a; }
          .eo-cat .row .amt span { color:#94a3b8; font-weight:500; font-size:12px; margin-left:6px; }
          .eo-cat .track { height:8px; background:#f1f5f9; border-radius:99px; overflow:hidden; }
          .eo-cat .fill { height:100%; background:#4f46e5; border-radius:99px; }

          .eo-note { border:1px solid #e7e9ee; border-radius:12px; padding:12px 16px; margin-bottom:10px;
                     font-size:14px; color:#334155; display:flex; gap:10px; align-items:flex-start; }
          .eo-note .tag { font-size:11px; font-weight:600; text-transform:uppercase; letter-spacing:0.04em;
                          padding:2px 8px; border-radius:6px; white-space:nowrap; }
          .eo-note.warn .tag { background:#fef3c7; color:#92400e; }
          .eo-note.tip .tag { background:#eef2ff; color:#3730a3; }
          .eo-ok { background:#ecfdf5; border:1px solid #d1fae5; border-radius:12px;
                   padding:14px 18px; color:#065f46; font-size:14px; }
        </style>
        """,
        unsafe_allow_html=True,
    )


def _altair_theme():
    return {
        "config": {
            "view": {"stroke": "transparent"},
            "font": "Inter",
            "axis": {
                "labelColor": MUTED, "titleColor": MUTED, "labelFontSize": 12,
                "domainColor": LINE, "tickColor": LINE, "grid": False, "titleFontWeight": 500,
            },
            "axisY": {"gridColor": "#f1f5f9", "grid": True},
            "legend": {"labelColor": "#475569", "titleColor": "#475569", "labelFontSize": 12, "symbolType": "square"},
        }
    }


alt.themes.register("eo", _altair_theme)
alt.themes.enable("eo")


# --------------------------------------------------------------------------- #
# Components
# --------------------------------------------------------------------------- #
def header() -> None:
    st.markdown(
        f"""
        <div class="eo-brand">
          <div class="eo-logo">€</div>
          <div class="eo-title">{t['title']}</div>
        </div>
        <p class="eo-sub">{t['subtitle']}</p>
        """,
        unsafe_allow_html=True,
    )


def kpi_grid(totals: dict, tx: int) -> None:
    cards = [
        (t["expenses"], f"{fmt(totals['total_spend'], lang)}<small>€</small>", EXPENSE),
        (t["incomes"], f"{fmt(totals['total_incomes'], lang)}<small>€</small>", INCOME),
        (t["balance"], f"{fmt(totals['balance'], lang)}<small>€</small>", PRIMARY),
        (t["avg"], f"{fmt(totals['avg_transaction'], lang)}<small>€</small>", None),
        (t["median"], f"{fmt(totals['median_transaction'], lang)}<small>€</small>", None),
        (t["tx"], str(tx), None),
    ]
    html = '<div class="eo-grid">'
    for label, value, accent in cards:
        cls = "eo-card accent" if accent else "eo-card"
        style = f'style="--ac:{accent}"' if accent else ""
        html += f'<div class="{cls}" {style}><div class="lab">{label}</div><div class="val">{value}</div></div>'
    html += "</div>"
    st.markdown(html, unsafe_allow_html=True)


def category_panel(breakdown: list[dict]) -> None:
    rows = ""
    for c in breakdown:
        pct = c["share"] * 100
        rows += (
            f'<div class="row"><div class="top">'
            f'<span class="name">{cat_label(c["category"], lang)}</span>'
            f'<span class="amt">{fmt(c["amount"], lang)} €<span>{pct:.0f}%</span></span></div>'
            f'<div class="track"><div class="fill" style="width:{max(pct, 1):.0f}%"></div></div></div>'
        )
    st.markdown(f'<div class="eo-cat">{rows}</div>', unsafe_allow_html=True)


def category_chart(breakdown: list[dict]) -> alt.Chart:
    df = pd.DataFrame(breakdown)
    df["label"] = df["category"].map(lambda c: cat_label(c, lang))
    df["pct"] = (df["share"] * 100).round(1)
    return (
        alt.Chart(df)
        .mark_bar(cornerRadiusEnd=5, color=PRIMARY, size=20)
        .encode(
            x=alt.X("amount:Q", title="€", axis=alt.Axis(format="~s")),
            y=alt.Y("label:N", sort="-x", title=None),
            tooltip=[
                alt.Tooltip("label:N", title=t["amount"]),
                alt.Tooltip("amount:Q", title="€", format=",.2f"),
                alt.Tooltip("pct:Q", title="%", format=".1f"),
            ],
        )
        .properties(height=max(200, 34 * len(df)))
    )


def monthly_chart(monthly: list[dict]) -> alt.LayerChart:
    df = pd.DataFrame(monthly)
    long = df.melt(
        id_vars="month", value_vars=["incomes", "expenses"], var_name="type", value_name="value",
    ).replace({"incomes": t["incomes"], "expenses": t["expenses"]})

    bars = (
        alt.Chart(long)
        .mark_bar(cornerRadiusEnd=4, size=22)
        .encode(
            x=alt.X("month:N", title=None),
            xOffset="type:N",
            y=alt.Y("value:Q", title="€", axis=alt.Axis(format="~s")),
            color=alt.Color(
                "type:N", title=None,
                scale=alt.Scale(domain=[t["incomes"], t["expenses"]], range=[INCOME, EXPENSE]),
                legend=alt.Legend(orient="top", direction="horizontal"),
            ),
            tooltip=[
                alt.Tooltip("month:N", title=t["month"]),
                alt.Tooltip("type:N", title=""),
                alt.Tooltip("value:Q", title="€", format=",.2f"),
            ],
        )
    )
    line = (
        alt.Chart(df)
        .mark_line(point=alt.OverlayMarkDef(filled=True, size=55, color=PRIMARY), color=PRIMARY, strokeWidth=2)
        .encode(
            x="month:N",
            y="balance:Q",
            tooltip=[
                alt.Tooltip("month:N", title=t["month"]),
                alt.Tooltip("balance:Q", title=t["balance"], format=",.2f"),
            ],
        )
    )
    return (bars + line).properties(height=340)


def notes(anomalies: list[str], recommendations: list[str]) -> None:
    if not anomalies and not recommendations:
        st.markdown(f'<div class="eo-ok">{t["all_good"]}</div>', unsafe_allow_html=True)
        return
    html = ""
    for a in anomalies:
        html += f'<div class="eo-note warn"><span class="tag">{t["anomalies"]}</span><span>{a}</span></div>'
    for r in recommendations:
        html += f'<div class="eo-note tip"><span class="tag">{t["recommendations"]}</span><span>{r}</span></div>'
    st.markdown(html, unsafe_allow_html=True)


def render_results(data: dict) -> None:
    totals = data["totals"]
    hs = data["human_summary"]

    summary = t["summary"].format(total=fmt(hs["total_spent"], lang), tx=hs["transactions"], msg=hs["message"])
    st.markdown(f'<div class="eo-summary">{summary}</div>', unsafe_allow_html=True)

    st.markdown(f'<div class="eo-eyebrow">{t["overview"]}</div>', unsafe_allow_html=True)
    kpi_grid(totals, hs["transactions"])

    if data["category_breakdown"]:
        st.markdown(f'<div class="eo-eyebrow">{t["by_category"]}</div>', unsafe_allow_html=True)
        left, right = st.columns([3, 2], gap="large")
        with left:
            st.altair_chart(category_chart(data["category_breakdown"]), use_container_width=True)
        with right:
            category_panel(data["category_breakdown"])

    if data["monthly_balance"]:
        st.markdown(f'<div class="eo-eyebrow">{t["monthly"]}</div>', unsafe_allow_html=True)
        st.altair_chart(monthly_chart(data["monthly_balance"]), use_container_width=True)

    st.markdown(f'<div class="eo-eyebrow">{t["anomalies"]} · {t["recommendations"]}</div>', unsafe_allow_html=True)
    notes(data.get("anomalies") or [], data.get("recommendations") or [])

    if data.get("ai_enabled") and data.get("ai_summary"):
        st.markdown(f'<div class="eo-eyebrow">{t["ai"]}</div>', unsafe_allow_html=True)
        st.write(data["ai_summary"])


# --------------------------------------------------------------------------- #
# App
# --------------------------------------------------------------------------- #
st.set_page_config(page_title="Expense Optimizer", page_icon="€", layout="wide")
inject_css()

with st.sidebar:
    lang = "es" if st.radio("Idioma · Language", ["Español", "English"]) == "Español" else "en"
    t = TEXTS[lang]
    st.markdown(f"#### {t['settings']}")
    banks = fetch_banks(lang)
    bank = banks[st.selectbox(t["bank"], list(banks.keys()))]
    uploaded = st.file_uploader(t["upload"], type=["csv", "xlsx"], help=t["upload_help"])

header()

if not uploaded:
    st.markdown(
        f'<div class="eo-summary" style="margin-top:28px"><strong>{t["empty_title"]}</strong><br>{t["empty_body"]}</div>',
        unsafe_allow_html=True,
    )
else:
    with st.spinner(t["analyzing"]):
        data, error = analyze_file(uploaded, lang, bank)
    if error == "connection":
        st.error(t["err_connection"].format(base=API_BASE))
    elif error:
        st.error(t["err_format"].format(detail=error))
    else:
        render_results(data)
