"""Streamlit front-end for the Expense Optimizer API.

Talks to the REST API over HTTP only (no backend imports), so it runs locally
or in Docker independently. The visual layer is a custom design system injected
via CSS rather than Streamlit's defaults.
"""

import os
from typing import Any

import altair as alt
import pandas as pd
import requests
import streamlit as st
from streamlit.runtime.uploaded_file_manager import UploadedFile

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
    """Return ``{display name: bank key}`` from the API, with an offline fallback."""
    fallback = {"CaixaBank": "caixabank", "Genérico" if lang == "es" else "Generic": "generic"}
    try:
        resp = requests.get(f"{API_BASE}/banks", timeout=3)
        resp.raise_for_status()
        return {b["name"]: b["key"] for b in resp.json()["banks"]} or fallback
    except (requests.RequestException, KeyError, ValueError):
        return fallback


def analyze_file(
    file: UploadedFile, lang: str, bank: str
) -> tuple[dict[str, Any] | None, str | None]:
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


#: Must match ``server.maxUploadSize`` in .streamlit/config.toml and the API's MAX_UPLOAD_MB.
MAX_UPLOAD_MB = 5

# --------------------------------------------------------------------------- #
# i18n
# --------------------------------------------------------------------------- #
TEXTS = {
    "es": {
        "subtitle": "Convierte tu extracto bancario en información clara sobre tus gastos.",
        "bank": "Banco",
        "upload": "Arrastra tu extracto o haz clic para subirlo · CSV o XLSX",
        "drop": "Arrastra aquí tu extracto",
        "limit": "Máximo {mb} MB · CSV o XLSX",
        "browse": "Elegir archivo",
        "empty_title": "Sube un extracto para empezar",
        "empty_body": "Elige tu banco arriba y sube un archivo CSV o XLSX para ver el análisis.",
        "analyzing": "Analizando tus gastos…",
        "err_connection": "No se puede conectar con la API en {base}. Asegúrate de que el backend está en marcha.",
        "err_format": "La API no pudo procesar el archivo: {detail}",
        "expenses": "Gastos",
        "incomes": "Ingresos",
        "balance": "Balance",
        "avg": "Gasto medio",
        "median": "Gasto mediano",
        "tx": "Movimientos",
        "by_category": "Distribución por categoría",
        "monthly": "Evolución mensual",
        "insights": "A revisar y recomendaciones",
        "month": "Mes",
        "anomaly_tag": "A revisar",
        "rec_tag": "Recomendación",
        "all_good": "Todo bajo control. No se detectaron gastos fuera de lo habitual.",
        "ai": "Análisis con IA",
        "summary": "Has gastado <b>{total} €</b> en <b>{tx}</b> movimientos. {msg}",
    },
    "en": {
        "subtitle": "Turn your bank statement into clear insight about your spending.",
        "bank": "Bank",
        "upload": "Drag your statement or click to upload · CSV or XLSX",
        "drop": "Drag and drop your statement here",
        "limit": "Up to {mb} MB · CSV or XLSX",
        "browse": "Browse files",
        "empty_title": "Upload a statement to get started",
        "empty_body": "Pick your bank above and upload a CSV or XLSX file to see the analysis.",
        "analyzing": "Analyzing your spending…",
        "err_connection": "Cannot reach the API at {base}. Make sure the backend is running.",
        "err_format": "The API could not process the file: {detail}",
        "expenses": "Expenses",
        "incomes": "Income",
        "balance": "Balance",
        "avg": "Avg. expense",
        "median": "Median expense",
        "tx": "Transactions",
        "by_category": "Spending by category",
        "monthly": "Monthly evolution",
        "insights": "Review and recommendations",
        "month": "Month",
        "anomaly_tag": "Review",
        "rec_tag": "Tip",
        "all_good": "All under control. No unusual expenses detected.",
        "ai": "AI analysis",
        "summary": "You spent <b>{total} €</b> across <b>{tx}</b> transactions. {msg}",
    },
}

CATEGORY_LABELS = {
    "es": {
        "rent": "Alquiler",
        "groceries": "Supermercado",
        "transport": "Transporte",
        "restaurants": "Restaurantes",
        "subscriptions": "Suscripciones",
        "utilities": "Suministros",
        "health": "Salud",
        "shopping": "Compras",
        "entertainment": "Ocio",
        "services": "Servicios",
        "clothing": "Ropa",
        "other": "Otros",
    },
    "en": {
        "rent": "Rent",
        "groceries": "Groceries",
        "transport": "Transport",
        "restaurants": "Restaurants",
        "subscriptions": "Subscriptions",
        "utilities": "Utilities",
        "health": "Health",
        "shopping": "Shopping",
        "entertainment": "Entertainment",
        "services": "Services",
        "clothing": "Clothing",
        "other": "Other",
    },
}


def cat_label(category: str, lang: str) -> str:
    """Return the localized label for a category key."""
    return CATEGORY_LABELS[lang].get(category, category.capitalize())


def fmt(value: float | None, lang: str) -> str:
    """Format a number using the locale's thousands/decimal separators."""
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
  @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700&family=Inter:wght@400;500;600&display=swap');

  html, body, .stApp, [class*="css"], button, input, select, textarea,
  p, span, div, label, li, td, th, h1, h2, h3, h4 {
      font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif !important;
      -webkit-font-smoothing: antialiased;
  }
  .eo-name, .eo-kpi .val, .eo-eyebrow, .eo-logo, .eo-summary b, .eo-row .amt {
      font-family: 'Plus Jakarta Sans', 'Inter', sans-serif !important;
  }

  #MainMenu, footer, header, [data-testid="stSidebar"], [data-testid="collapsedControl"] { display: none !important; }
  .stApp { background: #f4f5f7; }
  .block-container { padding: 2.4rem 2.6rem 5rem; max-width: 1240px; }

  .eo-brand { display:flex; align-items:center; gap:15px; }
  .eo-logo { width:46px; height:46px; border-radius:13px; background:#4f46e5; color:#fff;
             display:flex; align-items:center; justify-content:center; font-weight:600; font-size:21px; }
  .eo-name { font-size:22px; font-weight:600; color:#0f172a; letter-spacing:-0.5px; line-height:1.2; }
  .eo-tag { font-size:13.5px; color:#64748b; margin-top:4px; }

  .eo-eyebrow { font-size:13px; font-weight:600; color:#0f172a; margin:2px 0 20px; letter-spacing:0.01em; }
  .eo-eyebrow span { color:#94a3b8; font-weight:500; }

  .eo-summary { background:#fff; border:1px solid #e9ebf0; border-left:4px solid #4f46e5;
                border-radius:14px; padding:20px 24px; color:#475569; font-size:15px; line-height:1.6; }
  .eo-summary b { color:#0f172a; font-weight:600; }

  .eo-grid { display:grid; grid-template-columns:repeat(6,1fr); gap:16px; margin:26px 0 10px; }
  .eo-kpi { background:#fff; border:1px solid #e9ebf0; border-radius:16px; padding:20px 22px; }
  .eo-kpi .lab { font-size:11.5px; font-weight:600; text-transform:uppercase; letter-spacing:0.06em; color:#94a3b8; }
  .eo-kpi .val { font-size:25px; font-weight:600; color:#0f172a; margin-top:12px; letter-spacing:-0.7px;
                 white-space:nowrap; font-feature-settings:'tnum'; }
  .eo-kpi .val small { font-size:14px; font-weight:500; color:#aab2c0; margin-left:4px; letter-spacing:0; }
  .eo-kpi.up { border-left:4px solid #0e9f6e; }
  .eo-kpi.down { border-left:4px solid #e02424; }
  .eo-kpi.bal { border-left:4px solid #4f46e5; }
  @media (max-width:1100px){ .eo-grid{ grid-template-columns:repeat(3,1fr); } }

  .eo-cat { display:grid; grid-template-columns:1fr 1fr; gap:22px 48px; margin-top:6px; }
  .eo-row .top { display:flex; justify-content:space-between; align-items:baseline; margin-bottom:10px; }
  .eo-row .name { font-size:14px; font-weight:500; color:#475569; }
  .eo-row .amt { font-size:14px; font-weight:600; color:#0f172a; font-feature-settings:'tnum'; }
  .eo-row .amt span { color:#94a3b8; font-weight:500; font-size:12px; margin-left:8px; }
  .eo-row .track { height:9px; background:#eef0f3; border-radius:99px; overflow:hidden; }
  .eo-row .fill { height:100%; background:#4f46e5; border-radius:99px; }
  @media (max-width:1100px){ .eo-cat{ grid-template-columns:1fr; } }

  .eo-note { border:1px solid #eef0f3; border-radius:12px; padding:14px 16px; margin-bottom:12px;
             font-size:14px; color:#334155; display:flex; gap:12px; align-items:flex-start; line-height:1.5; }
  .eo-note .tag { font-size:11px; font-weight:600; padding:4px 10px; border-radius:7px; white-space:nowrap; margin-top:1px; }
  .eo-note.warn .tag { background:#fef3c7; color:#92400e; }
  .eo-note.tip .tag { background:#eef2ff; color:#3730a3; }
  .eo-ok { color:#475569; font-size:14px; padding:8px 2px; }

  section[data-testid="stFileUploaderDropzone"] { background:#fff; border:1.5px dashed #cbd0d8; border-radius:14px; padding:14px 20px; }
  section[data-testid="stFileUploaderDropzone"]:hover { border-color:#4f46e5; background:#fafaff; }
  section[data-testid="stFileUploaderDropzone"] button { border-radius:10px !important; }

  div[data-testid="stRadio"] label { font-size:13.5px; }
  div[data-testid="stVerticalBlockBorderWrapper"] { background:#fff; border-radius:18px; border-color:#e9ebf0 !important; }
  div[data-testid="stVerticalBlockBorderWrapper"] > div { padding: 10px 8px; }
</style>
"""


def _altair_theme() -> dict[str, Any]:
    return {
        "config": {
            "view": {"stroke": "transparent"},
            "font": "Inter",
            "axis": {
                "labelColor": MUTED,
                "titleColor": MUTED,
                "labelFontSize": 12,
                "domainColor": LINE,
                "tickColor": LINE,
                "grid": False,
                "titleFontWeight": 500,
            },
            "axisY": {"gridColor": "#eef0f3", "grid": True, "title": None},
            "legend": {
                "labelColor": "#475569",
                "titleColor": "#475569",
                "labelFontSize": 12,
                "symbolType": "circle",
            },
        }
    }


alt.themes.register("eo", _altair_theme)
alt.themes.enable("eo")


# --------------------------------------------------------------------------- #
# Components
# --------------------------------------------------------------------------- #
def eyebrow(text: str, sub: str = "") -> None:
    """Render a small uppercase section heading."""
    extra = f" <span>· {sub}</span>" if sub else ""
    st.markdown(f'<div class="eo-eyebrow">{text}{extra}</div>', unsafe_allow_html=True)


def localize_uploader(texts: dict[str, str]) -> None:
    """Translate the file uploader's built-in labels.

    Streamlit hardcodes them in English, so the original text is hidden and the
    localized one is drawn with ``::after``.
    """
    zone = 'section[data-testid="stFileUploaderDropzone"]'
    instr = f'{zone} div[data-testid="stFileUploaderDropzoneInstructions"] > div'
    limit = texts["limit"].format(mb=MAX_UPLOAD_MB)
    st.markdown(
        f"""<style>
  {instr} > span, {instr} > small, {zone} > button {{ font-size:0 !important; }}
  {instr} > span::after {{ content:"{texts['drop']}"; font-size:1rem; }}
  {instr} > small::after {{ content:"{limit}"; font-size:.875rem; }}
  {zone} > button::after {{ content:"{texts['browse']}"; font-size:1rem; }}
</style>""",
        unsafe_allow_html=True,
    )


def spacer(px: int = 24) -> None:
    """Insert vertical whitespace."""
    st.markdown(f'<div style="height:{px}px"></div>', unsafe_allow_html=True)


def kpi_grid(totals: dict[str, Any], tx: int) -> None:
    """Render the KPI cards (spend, income, balance, transactions)."""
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


def category_panel(breakdown: list[dict[str, Any]]) -> None:
    """Render the per-category spending bars."""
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


def monthly_chart(monthly: list[dict[str, Any]]) -> alt.LayerChart:
    """Build the monthly income/expense bars with the balance line on top."""
    df = pd.DataFrame(monthly)
    long = df.melt(
        id_vars="month",
        value_vars=["incomes", "expenses"],
        var_name="type",
        value_name="value",
    ).replace({"incomes": t["incomes"], "expenses": t["expenses"]})

    bars = (
        alt.Chart(long)
        .mark_bar(cornerRadius=3)
        .encode(
            x=alt.X("month:N", title=None, axis=alt.Axis(labelAngle=0)),
            xOffset="type:N",
            y=alt.Y("value:Q", title=None, axis=alt.Axis(format="~s")),
            color=alt.Color(
                "type:N",
                title=None,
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
        .mark_line(
            point=alt.OverlayMarkDef(filled=True, size=45, color=PRIMARY),
            color=PRIMARY,
            strokeWidth=2,
        )
        .encode(
            x="month:N",
            y="balance:Q",
            tooltip=[
                alt.Tooltip("month:N", title=t["month"]),
                alt.Tooltip("balance:Q", title=t["balance"], format=",.2f"),
            ],
        )
    )
    chart: alt.LayerChart = (bars + line).properties(height=300).configure_legend(labelFontSize=12)
    return chart


def notes(anomalies: list[str], recommendations: list[str]) -> None:
    """Render anomalies and recommendations as tagged notes."""
    if not anomalies and not recommendations:
        st.markdown(f'<div class="eo-ok">{t["all_good"]}</div>', unsafe_allow_html=True)
        return
    html = ""
    for a in anomalies[:6]:
        html += f'<div class="eo-note warn"><span class="tag">{t["anomaly_tag"]}</span><span>{a}</span></div>'
    for r in recommendations:
        html += f'<div class="eo-note tip"><span class="tag">{t["rec_tag"]}</span><span>{r}</span></div>'
    st.markdown(html, unsafe_allow_html=True)


def render_results(data: dict[str, Any]) -> None:
    """Render the full dashboard for one analysis response."""
    totals, hs = data["totals"], data["human_summary"]

    summary = t["summary"].format(
        total=fmt(hs["total_spent"], lang), tx=hs["transactions"], msg=hs["message"]
    )
    st.markdown(f'<div class="eo-summary">{summary}</div>', unsafe_allow_html=True)
    kpi_grid(totals, hs["transactions"])

    spacer(26)
    left, right = st.columns([7, 5], gap="large")
    with left, st.container(border=True):
        eyebrow(t["monthly"])
        if data["monthly_balance"]:
            st.altair_chart(monthly_chart(data["monthly_balance"]), use_container_width=True)  # type: ignore[call-overload]
    with right, st.container(border=True):
        eyebrow(t["insights"])
        notes(data.get("anomalies") or [], data.get("recommendations") or [])

    if data["category_breakdown"]:
        spacer(26)
        with st.container(border=True):
            eyebrow(t["by_category"])
            category_panel(data["category_breakdown"])

    if data.get("ai_enabled") and data.get("ai_summary"):
        spacer(26)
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
    lang = (
        "es"
        if st.radio("lang", ["Español", "English"], horizontal=True, label_visibility="collapsed")
        == "Español"
        else "en"
    )
t = TEXTS[lang]
localize_uploader(t)

with head_l:
    st.markdown(
        f"""<div class="eo-brand">
              <div class="eo-logo">€</div>
              <div><div class="eo-name">Expense Optimizer</div><div class="eo-tag">{t['subtitle']}</div></div>
            </div>""",
        unsafe_allow_html=True,
    )

spacer(18)
ctrl_l, ctrl_r = st.columns([4, 8], gap="large")
with ctrl_l:
    banks = fetch_banks(lang)
    bank = banks[st.selectbox(t["bank"], list(banks.keys()), label_visibility="collapsed")]
with ctrl_r:
    uploaded = st.file_uploader(t["upload"], type=["csv", "xlsx"], label_visibility="collapsed")

spacer(22)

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
    elif error or data is None:
        st.error(t["err_format"].format(detail=error))
    else:
        render_results(data)
