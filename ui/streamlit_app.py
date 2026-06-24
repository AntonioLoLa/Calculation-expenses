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

    ordered, seen = [], set()
    for url in (env, "http://api:8000", "http://localhost:8000"):
        if url and url not in seen:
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
    """Return (data, error). The error distinguishes connectivity from rejection."""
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
        "subtitle": "Convierte tu extracto bancario en información clara sobre tus gastos.",
        "bank": "Banco",
        "upload": "Arrastra tu extracto o haz clic para subirlo · CSV o XLSX",
        "empty_title": "Sube un extracto para empezar",
        "empty_body": "Elige tu banco arriba y sube un archivo CSV o XLSX para ver el análisis.",
        "analyzing": "Analizando tus gastos…",
        "err_connection": "No se puede conectar con la API en {base}. Asegúrate de que el backend está en marcha.",
        "err_format": "La API no pudo procesar el archivo: {detail}",
        "expenses": "Gastos", "incomes": "Ingresos", "balance": "Balance",
        "avg": "Gasto medio", "median": "Gasto mediano", "tx": "Movimientos",
        "by_category": "Distribución por categoría",
        "monthly": "Evolución mensual",
        "insights": "A revisar y recomendaciones",
        "month": "Mes",
        "anomaly_tag": "A revisar", "rec_tag": "Recomendación",
        "all_good": "Todo bajo control. No se detectaron gastos fuera de lo habitual.",
        "ai": "Análisis con IA",
        "summary": "Has gastado <b>{total} €</b> en <b>{tx}</b> movimientos. {msg}",
    },
    "en": {
        "subtitle": "Turn your bank statement into clear insight about your spending.",
        "bank": "Bank",
        "upload": "Drag your statement or click to upload · CSV or XLSX",
        "empty_title": "Upload a statement to get started",
        "empty_body": "Pick your bank above and upload a CSV or XLSX file to see the analysis.",
        "analyzing": "Analyzing your spending…",
        "err_connection": "Cannot reach the API at {base}. Make sure the backend is running.",
        "err_format": "The API could not process the file: {detail}",
        "expenses": "Expenses", "incomes": "Income", "balance": "Balance",
        "avg": "Avg. expense", "median": "Median expense", "tx": "Transactions",
        "by_category": "Spending by category",
        "monthly": "Monthly evolution",
        "insights": "Review and recommendations",
        "month": "Month",
        "anomaly_tag": "Review", "rec_tag": "Tip",
        "all_good": "All under control. No unusual expenses detected.",
        "ai": "AI analysis",
        "summary": "You spent <b>{total} €</b> across <b>{tx}</b> transactions. {msg}",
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
CSS = """
<style>
  @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
  html, body, [class*="css"], .stApp { font-family: 'Inter', sans-serif; }
  #MainMenu, footer, header, [data-testid="stSidebar"], [data-testid="collapsedControl"] { display: none !important; }
  .stApp { background: #f5f6f8; }
  .block-container { padding: 1.6rem 2rem 4rem; max-width: 1200px; }

  .eo-topbar { display:flex; align-items:center; justify-content:space-between; gap:16px;
               background:#fff; border:1px solid #e7e9ee; border-radius:18px; padding:16px 22px; margin-bottom:18px; }
  .eo-brand { display:flex; align-items:center; gap:13px; }
  .eo-logo { width:42px; height:42px; border-radius:12px; background:#4f46e5; color:#fff;
             display:flex; align-items:center; justify-content:center; font-weight:600; font-size:20px; }
  .eo-name { font-size:20px; font-weight:600; color:#0f172a; letter-spacing:-0.4px; line-height:1.15; }
  .eo-tag { font-size:13px; color:#64748b; margin-top:1px; }

  .eo-eyebrow { font-size:13px; font-weight:600; color:#0f172a; margin:0 0 14px; letter-spacing:-0.1px; }
  .eo-eyebrow span { color:#94a3b8; font-weight:500; }

  .eo-summary { background:#fff; border:1px solid #e7e9ee; border-left:4px solid #4f46e5;
                border-radius:14px; padding:15px 20px; color:#334155; font-size:15px; line-height:1.5; }

  .eo-grid { display:grid; grid-template-columns:repeat(6,1fr); gap:14px; margin:18px 0 6px; }
  .eo-kpi { background:#fff; border:1px solid #e7e9ee; border-radius:16px; padding:16px 18px; }
  .eo-kpi .lab { font-size:12px; font-weight:600; text-transform:uppercase; letter-spacing:0.04em; color:#94a3b8; }
  .eo-kpi .val { font-size:23px; font-weight:600; color:#0f172a; margin-top:7px; letter-spacing:-0.6px; white-space:nowrap; }
  .eo-kpi .val small { font-size:14px; font-weight:500; color:#94a3b8; margin-left:3px; }
  .eo-kpi.up { box-shadow: inset 4px 0 0 #0e9f6e; }
  .eo-kpi.down { box-shadow: inset 4px 0 0 #e02424; }
  .eo-kpi.bal { box-shadow: inset 4px 0 0 #4f46e5; }
  @media (max-width:1100px){ .eo-grid{ grid-template-columns:repeat(3,1fr); } }

  .eo-cat { display:grid; grid-template-columns:1fr 1fr; gap:14px 32px; }
  .eo-row .top { display:flex; justify-content:space-between; align-items:baseline; margin-bottom:7px; }
  .eo-row .name { font-size:14px; font-weight:500; color:#334155; }
  .eo-row .amt { font-size:14px; font-weight:600; color:#0f172a; }
  .eo-row .amt span { color:#94a3b8; font-weight:500; font-size:12px; margin-left:7px; }
  .eo-row .track { height:8px; background:#eef0f3; border-radius:99px; overflow:hidden; }
  .eo-row .fill { height:100%; background:#4f46e5; border-radius:99px; }
  @media (max-width:1100px){ .eo-cat{ grid-template-columns:1fr; } }

  .eo-note { border:1px solid #eef0f3; border-radius:12px; padding:12px 14px; margin-bottom:10px;
             font-size:14px; color:#334155; display:flex; gap:11px; align-items:flex-start; line-height:1.45; }
  .eo-note .tag { font-size:11px; font-weight:600; padding:3px 9px; border-radius:7px; white-space:nowrap; margin-top:1px; }
  .eo-note.warn .tag { background:#fef3c7; color:#92400e; }
  .eo-note.tip .tag { background:#eef2ff; color:#3730a3; }
  .eo-ok { color:#475569; font-size:14px; padding:6px 2px; }

  div[data-testid="stFileUploaderDropzone"] { background:#fff; border:1.5px dashed #cbd0d8; border-radius:16px; padding:10px 18px; }
  div[data-testid="stFileUploaderDropzone"]:hover { border-color:#4f46e5; background:#fafaff; }
  div[data-testid="stFileUploaderDropzone"] button { border-radius:10px !important; }

  div[data-testid="stRadio"] label { font-size:13px; }
  div[data-testid="stVerticalBlockBorderWrapper"] { background:#fff; border-radius:18px; }
</style>
"""


def _altair_theme():
    return {
        "config": {
            "view": {"stroke": "transparent"},
            "font": "Inter",
            "axis": {
                "labelColor": MUTED, "titleColor": MUTED, "labelFontSize": 12,
                "domainColor": LINE, "tickColor": LINE, "grid": False, "titleFontWeight": 500,
            },
            "axisY": {"gridColor": "#eef0f3", "grid": True, "title": None},
            "legend": {"labelColor": "#475569", "titleColor": "#475569", "labelFontSize": 12, "symbolType": "circle"},
        }
    }


alt.themes.register("eo", _altair_theme)
alt.themes.enable("eo")


# --------------------------------------------------------------------------- #
# Components
# --------------------------------------------------------------------------- #
def eyebrow(text: str, sub: str = "") -> None:
    extra = f" <span>· {sub}</span>" if sub else ""
    st.markdown(f'<div class="eo-eyebrow">{text}{extra}</div>', unsafe_allow_html=True)


def kpi_grid(totals: dict, tx: int) -> None:
    cards = [
        ("down", t["expenses"], f"{fmt(totals['total_spend'], lang)}<small>€</small>"),
        ("up", t["incomes"], f"{fmt(totals['total_incomes'], lang)}<small>€</small>"),
        ("bal", t["balance"], f"{fmt(totals['balance'], lang)}<small>€</small>"),
        ("", t["avg"], f"{fmt(totals['avg_transaction'], lang)}<small>€</small>"),
        ("", t["median"], f"{fmt(totals['median_transaction'], lang)}<small>€</small>"),
        ("", t["tx"], str(tx)),
    ]
    html = '<div class="eo-grid">'
    for cls, label, value in cards:
        html += f'<div class="eo-kpi {cls}"><div class="lab">{label}</div><div class="val">{value}</div></div>'
    st.markdown(html + "</div>", unsafe_allow_html=True)


def category_panel(breakdown: list[dict]) -> None:
    rows = ""
    for c in breakdown:
        pct = c["share"] * 100
        rows += (
            f'<div class="eo-row"><div class="top">'
            f'<span class="name">{cat_label(c["category"], lang)}</span>'
            f'<span class="amt">{fmt(c["amount"], lang)} €<span>{pct:.0f}%</span></span></div>'
            f'<div class="track"><div class="fill" style="width:{max(pct, 1.5):.1f}%"></div></div></div>'
        )
    st.markdown(f'<div class="eo-cat">{rows}</div>', unsafe_allow_html=True)


def monthly_chart(monthly: list[dict]) -> alt.LayerChart:
    df = pd.DataFrame(monthly)
    long = df.melt(
        id_vars="month", value_vars=["incomes", "expenses"], var_name="type", value_name="value",
    ).replace({"incomes": t["incomes"], "expenses": t["expenses"]})

    bars = (
        alt.Chart(long)
        .mark_bar(cornerRadius=3)
        .encode(
            x=alt.X("month:N", title=None, axis=alt.Axis(labelAngle=0)),
            xOffset="type:N",
            y=alt.Y("value:Q", title=None, axis=alt.Axis(format="~s")),
            color=alt.Color(
                "type:N", title=None,
                scale=alt.Scale(domain=[t["incomes"], t["expenses"]], range=[INCOME, EXPENSE]),
                legend=alt.Legend(orient="top", direction="horizontal", offset=4),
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
        .mark_line(point=alt.OverlayMarkDef(filled=True, size=45, color=PRIMARY), color=PRIMARY, strokeWidth=2)
        .encode(
            x="month:N", y="balance:Q",
            tooltip=[
                alt.Tooltip("month:N", title=t["month"]),
                alt.Tooltip("balance:Q", title=t["balance"], format=",.2f"),
            ],
        )
    )
    return (bars + line).properties(height=300).configure_legend(labelFontSize=12)


def notes(anomalies: list[str], recommendations: list[str]) -> None:
    if not anomalies and not recommendations:
        st.markdown(f'<div class="eo-ok">{t["all_good"]}</div>', unsafe_allow_html=True)
        return
    html = ""
    for a in anomalies[:6]:
        html += f'<div class="eo-note warn"><span class="tag">{t["anomaly_tag"]}</span><span>{a}</span></div>'
    for r in recommendations:
        html += f'<div class="eo-note tip"><span class="tag">{t["rec_tag"]}</span><span>{r}</span></div>'
    st.markdown(html, unsafe_allow_html=True)


def render_results(data: dict) -> None:
    totals, hs = data["totals"], data["human_summary"]

    summary = t["summary"].format(total=fmt(hs["total_spent"], lang), tx=hs["transactions"], msg=hs["message"])
    st.markdown(f'<div class="eo-summary">{summary}</div>', unsafe_allow_html=True)
    kpi_grid(totals, hs["transactions"])

    st.write("")
    left, right = st.columns([7, 5], gap="medium")
    with left:
        with st.container(border=True):
            eyebrow(t["monthly"])
            if data["monthly_balance"]:
                st.altair_chart(monthly_chart(data["monthly_balance"]), use_container_width=True)
    with right:
        with st.container(border=True):
            eyebrow(t["insights"])
            notes(data.get("anomalies") or [], data.get("recommendations") or [])

    if data["category_breakdown"]:
        st.write("")
        with st.container(border=True):
            eyebrow(t["by_category"])
            category_panel(data["category_breakdown"])

    if data.get("ai_enabled") and data.get("ai_summary"):
        st.write("")
        with st.container(border=True):
            eyebrow(t["ai"])
            st.write(data["ai_summary"])


# --------------------------------------------------------------------------- #
# App
# --------------------------------------------------------------------------- #
st.set_page_config(page_title="Expense Optimizer", page_icon="€", layout="wide")
st.markdown(CSS, unsafe_allow_html=True)

head_l, head_r = st.columns([6, 4], gap="medium")
with head_r:
    lang = "es" if st.radio("lang", ["Español", "English"], horizontal=True, label_visibility="collapsed") == "Español" else "en"
t = TEXTS[lang]

with head_l:
    st.markdown(
        f"""<div class="eo-brand">
              <div class="eo-logo">€</div>
              <div><div class="eo-name">Expense Optimizer</div><div class="eo-tag">{t['subtitle']}</div></div>
            </div>""",
        unsafe_allow_html=True,
    )

ctrl_l, ctrl_r = st.columns([4, 8], gap="medium")
with ctrl_l:
    banks = fetch_banks(lang)
    bank = banks[st.selectbox(t["bank"], list(banks.keys()), label_visibility="collapsed")]
with ctrl_r:
    uploaded = st.file_uploader(t["upload"], type=["csv", "xlsx"], label_visibility="collapsed")

st.write("")

if not uploaded:
    st.markdown(
        f'<div class="eo-summary"><b>{t["empty_title"]}</b><br>{t["empty_body"]}</div>',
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
