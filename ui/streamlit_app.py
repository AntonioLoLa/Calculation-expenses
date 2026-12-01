"""Streamlit front-end for the Expense Optimizer API.

Talks to the REST API over HTTP only (no backend imports), so it runs locally
or in Docker independently. Layout and cards are plain HTML/CSS for precise
alignment; Streamlit widgets are used only where interaction is needed.
"""

from __future__ import annotations

import html
import os
from pathlib import Path
from typing import Any

import altair as alt
import pandas as pd
import requests
import streamlit as st

ROOT = Path(__file__).resolve().parent.parent
SAMPLE_FILE = ROOT / "data" / "expenses_sample.csv"
TEMPLATES = {lang: ROOT / "data" / "templates" / f"template_{lang}.csv" for lang in ("es", "en")}
REPO_URL = "https://github.com/AntonioLoLa/expense-optimizer"

#: Must match ``server.maxUploadSize`` in .streamlit/config.toml and the API's MAX_UPLOAD_MB.
MAX_UPLOAD_MB = 5
#: Categories shown individually; the rest are folded into "Other".
MAX_CATEGORIES = 8

# --------------------------------------------------------------------------- #
# Palette: data colors are a CVD-validated categorical set (income, expenses,
# balance); UI chrome uses a separate brand accent so it never reads as data.
# --------------------------------------------------------------------------- #
INCOME = "#257de0"
EXPENSE = "#f47230"
BALANCE = "#00b894"
INK = "#191919"
MUTED = "#666666"
GRID = "#e7e7e7"
AXIS = "#c2c2c2"
ACCENT = "#4f46e5"


# --------------------------------------------------------------------------- #
# API
# --------------------------------------------------------------------------- #
@st.cache_resource(ttl=60, show_spinner=False)
def resolve_api_base() -> str:
    """Pick the first reachable API base URL across local and Docker setups.

    Cached because Streamlit reruns the whole script on every interaction and
    probing unreachable hosts would add latency to each click.
    """
    env = os.getenv("API_URL", "").strip().rstrip("/")
    env = env.removesuffix("/analyze")

    ordered: list[str] = []
    for url in (env, "http://api:8000", "http://localhost:8000"):
        if url and url not in ordered:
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
        banks = {b["name"]: b["key"] for b in resp.json()["banks"]}
    except (requests.RequestException, KeyError, ValueError):
        return fallback
    if lang == "en" and "Genérico" in banks:
        banks["Generic"] = banks.pop("Genérico")
    return banks or fallback


@st.cache_data(show_spinner=False, max_entries=16)
def analyze_bytes(
    name: str, content: bytes, lang: str, bank: str
) -> tuple[dict[str, Any] | None, str | None]:
    """Return ``(data, error)``; cached so reruns (e.g. opening a table) are instant."""
    try:
        resp = requests.post(
            f"{API_BASE}/analyze",
            files={"file": (name, content)},
            data={"lang": lang, "bank": bank},
            timeout=60,
        )
    except requests.RequestException:
        return None, "connection"
    if resp.status_code == 200:
        return resp.json(), None
    try:
        return None, str(resp.json().get("detail") or f"HTTP {resp.status_code}")
    except ValueError:
        return None, f"HTTP {resp.status_code}"


# --------------------------------------------------------------------------- #
# i18n
# --------------------------------------------------------------------------- #
TEXTS: dict[str, dict[str, str]] = {
    "es": {
        "tagline": "Analizador de extractos bancarios",
        "bank": "Banco",
        "file": "Extracto (CSV o XLSX)",
        "drop": "Arrastra aquí tu extracto",
        "limit": "Máximo {mb} MB · CSV o XLSX",
        "browse": "Elegir archivo",
        "try_sample": "Probar con datos de ejemplo",
        "template": "Descargar plantilla",
        "template_help": "CSV con las columnas fecha, concepto, importe. Úsala si tu banco no aparece en la lista.",
        "sample_badge": "Viendo datos de ejemplo",
        "clear_sample": "Quitar ejemplo",
        "hero_title": "Entiende en qué se va tu dinero, en segundos",
        "hero_body": "Sube el extracto de tu banco y obtén tus gastos por categoría, la evolución mes a mes y recomendaciones para ahorrar.",
        "step1_t": "Elige tu banco",
        "step1_b": "CaixaBank, BBVA, Santander, ING o genérico.",
        "step2_t": "Sube el extracto",
        "step2_b": "Exportado desde tu banca online, o rellena la plantilla.",
        "step3_t": "Revisa el análisis",
        "step3_b": "Gastos, ingresos, ahorro y avisos de gastos inusuales.",
        "format_title": "Formato esperado",
        "format_body": "Una fila por movimiento. <b>Ingresos en positivo</b>, <b>gastos en negativo</b>. Fechas AAAA-MM-DD. También vale <code>date, description, amount</code>.",
        "privacy": "Tu archivo se analiza en memoria y no se guarda.",
        "analyzing": "Analizando tus gastos…",
        "err_connection": "No se puede conectar con la API en {base}. Comprueba que el backend está en marcha.",
        "err_format": "No hemos podido leer el archivo. Comprueba que tenga columnas de fecha, concepto e importe, o usa la plantilla.",
        "overview": "Resumen",
        "tx_count": "{n} movimientos",
        "expenses": "Gastos",
        "incomes": "Ingresos",
        "balance": "Balance",
        "savings": "Tasa de ahorro",
        "avg_median": "Media {avg} € · Mediana {median} €",
        "months": "{n} meses",
        "month_1": "1 mes",
        "saving": "Ahorras en el periodo",
        "overspending": "Gastas más de lo que ingresas",
        "of_income": "de tus ingresos",
        "no_income": "Sin ingresos en el periodo",
        "monthly": "Evolución mensual",
        "monthly_sub": "Ingresos y gastos por mes, con el balance",
        "show_table": "Ver datos en tabla",
        "month": "Mes",
        "by_category": "Gasto por categoría",
        "by_category_sub": "% sobre el gasto total",
        "insights": "Avisos y recomendaciones",
        "insights_sub": "Detectados automáticamente",
        "anomaly_tag": "A revisar",
        "rec_tag": "Consejo",
        "all_good": "Todo en orden: no hay gastos fuera de lo habitual.",
        "ai": "Resumen con IA",
        "footer": "Código abierto en GitHub",
        "other": "Otros",
    },
    "en": {
        "tagline": "Bank statement analyzer",
        "bank": "Bank",
        "file": "Statement (CSV or XLSX)",
        "drop": "Drag and drop your statement here",
        "limit": "Up to {mb} MB · CSV or XLSX",
        "browse": "Browse files",
        "try_sample": "Try with sample data",
        "template": "Download template",
        "template_help": "CSV with date, description, amount columns. Use it if your bank isn't listed.",
        "sample_badge": "Viewing sample data",
        "clear_sample": "Clear sample",
        "hero_title": "See where your money goes, in seconds",
        "hero_body": "Upload your bank statement and get spending by category, month-by-month trends and tips to save.",
        "step1_t": "Pick your bank",
        "step1_b": "CaixaBank, BBVA, Santander, ING or generic.",
        "step2_t": "Upload the statement",
        "step2_b": "Exported from online banking, or fill in the template.",
        "step3_t": "Review the analysis",
        "step3_b": "Spending, income, savings and unusual-expense alerts.",
        "format_title": "Expected format",
        "format_body": "One row per transaction. <b>Income positive</b>, <b>expenses negative</b>. Dates YYYY-MM-DD. Spanish headers <code>fecha, concepto, importe</code> work too.",
        "privacy": "Your file is analyzed in memory and never stored.",
        "analyzing": "Analyzing your spending…",
        "err_connection": "Cannot reach the API at {base}. Make sure the backend is running.",
        "err_format": "We couldn't read the file. Check it has date, description and amount columns, or use the template.",
        "overview": "Overview",
        "tx_count": "{n} transactions",
        "expenses": "Expenses",
        "incomes": "Income",
        "balance": "Balance",
        "savings": "Savings rate",
        "avg_median": "Avg {avg} € · Median {median} €",
        "months": "{n} months",
        "month_1": "1 month",
        "saving": "Saved over the period",
        "overspending": "Spending more than you earn",
        "of_income": "of your income",
        "no_income": "No income in the period",
        "monthly": "Monthly evolution",
        "monthly_sub": "Income and expenses per month, with the balance",
        "show_table": "Show data table",
        "month": "Month",
        "by_category": "Spending by category",
        "by_category_sub": "% of total spending",
        "insights": "Alerts and tips",
        "insights_sub": "Detected automatically",
        "anomaly_tag": "Review",
        "rec_tag": "Tip",
        "all_good": "All good: no unusual expenses found.",
        "ai": "AI summary",
        "footer": "Open source on GitHub",
        "other": "Other",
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

MONTHS = {
    "es": ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"],
    "en": ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"],
}


def cat_label(category: str, lang: str) -> str:
    """Return the localized label for a category key."""
    return CATEGORY_LABELS[lang].get(category, category.capitalize())


def fmt(value: float | None, lang: str, decimals: int = 2) -> str:
    """Format a number using the locale's thousands/decimal separators."""
    if value is None:
        return "—"
    formatted = f"{value:,.{decimals}f}"
    if lang == "es":
        formatted = formatted.replace(",", "X").replace(".", ",").replace("X", ".")
    return formatted


def month_label(period: str, lang: str) -> str:
    """Turn ``2025-03`` into ``mar 2025`` / ``Mar 2025``."""
    try:
        year, month = period.split("-")
        return f"{MONTHS[lang][int(month) - 1]} {year}"
    except (ValueError, IndexError):
        return period


# --------------------------------------------------------------------------- #
# Styling
# --------------------------------------------------------------------------- #
CSS = f"""
<style>
  @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

  html, body, .stApp, button, input, select, textarea, p, span, div, label, li, td, th, h1, h2, h3 {{
    font-family: 'Inter', system-ui, -apple-system, 'Segoe UI', sans-serif !important;
    -webkit-font-smoothing: antialiased;
  }}
  #MainMenu, footer, header, [data-testid="stDecoration"], [data-testid="stSidebar"],
  [data-testid="collapsedControl"], [data-testid="stToolbar"] {{ display: none !important; }}

  .stApp {{ background: #f6f7f9; }}
  .block-container {{ max-width: 1180px; padding: 1.6rem 2rem 3rem; }}
  div[data-testid="stVerticalBlock"] {{ gap: 0; }}
  div[data-testid="stMarkdownContainer"], div[data-testid="stMarkdown"] {{ margin-bottom: 0 !important; }}
  div[data-testid="stMarkdownContainer"] > div {{ margin-bottom: 0; }}
  .eo-card, .st-key-controls, .st-key-chartcard, .st-key-chartcard * {{ box-sizing: border-box; }}
  div[data-testid="stElementContainer"]:has(> div > div > style),
  div[data-testid="stElementContainer"]:has(style:only-child) {{ display: none; }}

  /* ---------- nav ---------- */
  .eo-nav {{ display:flex; align-items:center; gap:12px; height:44px; }}
  .eo-logo {{ width:36px; height:36px; border-radius:10px; background:{ACCENT}; color:#fff;
             display:flex; align-items:center; justify-content:center; font-weight:700; font-size:17px; }}
  .eo-name {{ font-size:17px; font-weight:700; color:{INK}; letter-spacing:-.3px; line-height:1.1; }}
  .eo-tag {{ font-size:12.5px; color:{MUTED}; margin-top:2px; }}

  .st-key-langbox {{ display:flex; align-items:flex-end; }}
  .st-key-langbox [data-testid="stElementContainer"], .st-key-langbox [data-testid="stRadio"] {{
      width:auto !important; margin-left:auto; }}
  .st-key-langbox [role="radiogroup"] {{ background:#eceef2; border-radius:10px; padding:3px; gap:2px;
                                         display:inline-flex; flex-wrap:nowrap; }}
  .st-key-langbox label[data-baseweb="radio"] {{ margin:0; padding:6px 14px; border-radius:8px;
                                                cursor:pointer; transition:background .15s; }}
  .st-key-langbox label[data-baseweb="radio"] > div:first-child {{ display:none; }}
  .st-key-langbox label[data-baseweb="radio"] p {{ font-size:13px; font-weight:500; color:{MUTED}; }}
  .st-key-langbox label[data-baseweb="radio"]:has(input:checked) {{ background:#fff;
                                                box-shadow:0 1px 2px rgba(16,24,40,.08); }}
  .st-key-langbox label[data-baseweb="radio"]:has(input:checked) p {{ color:{INK}; font-weight:600; }}

  /* ---------- cards ---------- */
  .eo-card, .st-key-controls, .st-key-chartcard {{
    background:#fff; border:1px solid rgba(11,11,11,.08); border-radius:16px;
    box-shadow:0 1px 2px rgba(16,24,40,.04);
  }}
  .eo-card {{ padding:22px 24px; }}
  .st-key-controls {{ padding:18px 20px 18px; margin-top:18px; }}
  .st-key-chartcard {{ padding:22px 24px 10px; }}
  .eo-h {{ font-size:15px; font-weight:600; color:{INK}; letter-spacing:-.1px; }}
  .eo-sub {{ font-size:12.5px; color:{MUTED}; margin-top:3px; }}
  .eo-label {{ font-size:12.5px; font-weight:600; color:{INK}; line-height:18px; margin-bottom:8px; }}

  /* ---------- controls ---------- */
  section[data-testid="stFileUploaderDropzone"] {{ background:#fafbfc; border:1.5px dashed #cfd4dc;
        border-radius:12px; padding:10px 14px; min-height:0; }}
  section[data-testid="stFileUploaderDropzone"]:hover {{ border-color:{ACCENT}; background:#f7f7ff; }}
  section[data-testid="stFileUploaderDropzone"] button {{ border-radius:9px !important; }}
  div[data-testid="stFileUploaderDropzoneInstructions"] svg {{ width:28px; height:28px; color:{ACCENT}; }}
  div[data-baseweb="select"] > div {{ border-radius:10px; background:#fafbfc; min-height:44px; }}
  .stButton, .stDownloadButton {{ width:100%; }}
  .stButton button, .stDownloadButton button {{ border-radius:10px; min-height:42px; width:100%; }}
  .stButton button p, .stDownloadButton button p {{ font-size:14px; font-weight:600; }}
  .stDownloadButton button {{ background:#fff; border:1px solid #d5d9e0; color:{INK}; }}
  .stDownloadButton button:hover {{ border-color:{ACCENT}; color:{ACCENT}; }}
  .st-key-actions [data-testid="stElementContainer"] {{ width:100% !important; }}
  .st-key-actions .stDownloadButton {{ margin-top:8px; }}
  .st-key-actions .stDownloadButton div {{ width:100% !important; max-width:100% !important; }}
  .eo-privacy {{ font-size:12px; color:{MUTED}; margin-top:14px; display:flex; align-items:center; gap:6px; }}
  .eo-privacy svg {{ flex:none; }}
  .eo-badge {{ display:inline-flex; align-items:center; gap:8px; background:#eef2ff; color:#3730a3;
              font-size:12.5px; font-weight:600; padding:6px 12px; border-radius:999px; }}
  .eo-badge i {{ width:7px; height:7px; border-radius:50%; background:{ACCENT}; display:block; }}

  /* ---------- empty state ---------- */
  .eo-hero {{ margin-top:16px; padding:36px 36px 32px; }}
  .eo-hero h1 {{ font-size:30px; line-height:1.2; font-weight:700; color:{INK}; letter-spacing:-.8px;
                margin:0 0 10px; padding:0; }}
  .eo-hero p.lead {{ font-size:15.5px; color:{MUTED}; max-width:640px; margin:0; line-height:1.6; }}
  .eo-steps {{ display:grid; grid-template-columns:repeat(3,1fr); gap:16px; margin-top:28px; }}
  .eo-step {{ border:1px solid rgba(11,11,11,.07); border-radius:14px; padding:18px; background:#fafbfc; }}
  .eo-step .n {{ width:28px; height:28px; border-radius:8px; background:#eef2ff; color:{ACCENT};
                font-weight:700; font-size:13px; display:flex; align-items:center; justify-content:center; }}
  .eo-step .t {{ font-size:14.5px; font-weight:600; color:{INK}; margin-top:12px; }}
  .eo-step .b {{ font-size:13px; color:{MUTED}; margin-top:4px; line-height:1.5; }}
  .eo-format {{ margin-top:16px; display:grid; grid-template-columns:1fr 1.1fr; gap:28px; align-items:center; }}
  .eo-format p {{ font-size:13.5px; color:#444; line-height:1.6; margin:6px 0 0; }}
  .eo-format code {{ font-size:12px; background:#f1f3f5; padding:1px 5px; border-radius:5px; color:{INK}; }}
  table.eo-tbl {{ width:100%; border-collapse:collapse; font-size:13px; border:none; margin:0; }}
  table.eo-tbl tr, table.eo-tbl th, table.eo-tbl td {{ border-left:none; border-right:none; border-top:none; background:none; }}
  table.eo-tbl th {{ text-align:left; font-weight:600; color:{MUTED}; font-size:11.5px; text-transform:uppercase;
                    letter-spacing:.05em; padding:0 10px 8px; border-bottom:1px solid {GRID}; }}
  table.eo-tbl td {{ padding:8px 10px; border-bottom:1px solid #f0f0f0; color:{INK}; }}
  table.eo-tbl td.num {{ text-align:right; font-variant-numeric:tabular-nums; }}
  table.eo-tbl th.num {{ text-align:right; }}

  /* ---------- results ---------- */
  .eo-overview {{ display:flex; align-items:baseline; justify-content:space-between; gap:16px; margin:26px 2px 12px; }}
  .eo-overview .t {{ font-size:20px; font-weight:700; color:{INK}; letter-spacing:-.4px; }}
  .eo-overview .meta {{ font-size:13px; color:{MUTED}; }}
  .eo-summary {{ font-size:14.5px; color:#3d3d3d; margin:0 2px; padding-bottom:16px; line-height:1.6; }}
  .eo-summary b {{ color:{INK}; font-weight:600; }}

  .eo-kpis {{ display:grid; grid-template-columns:repeat(4,1fr); gap:16px; margin-bottom:16px; }}
  .eo-kpi {{ padding:20px 22px; }}
  .eo-kpi .lab {{ display:flex; align-items:center; gap:8px; font-size:13px; font-weight:500; color:{MUTED}; }}
  .eo-kpi .key {{ width:10px; height:10px; border-radius:3px; display:block; }}
  .eo-kpi .val {{ font-size:28px; font-weight:700; color:{INK}; margin-top:10px; letter-spacing:-.8px;
                 white-space:nowrap; line-height:1.15; }}
  .eo-kpi .val small {{ font-size:15px; font-weight:500; color:#8a8a8a; margin-left:3px; letter-spacing:0; }}
  .eo-kpi .foot {{ font-size:12.5px; color:{MUTED}; margin-top:8px; display:flex; align-items:center; gap:5px; }}
  .eo-kpi .foot.good {{ color:#006c10; }}
  .eo-kpi .foot.bad {{ color:#b42318; }}
  .eo-meter {{ height:8px; border-radius:99px; background:#e8eaff; margin-top:14px; overflow:hidden; }}
  .eo-meter i {{ display:block; height:100%; border-radius:99px; background:{ACCENT}; }}

  .eo-legend {{ display:flex; gap:18px; margin:14px 0 10px; font-size:12.5px; color:#444; }}
  .eo-legend span {{ display:inline-flex; align-items:center; gap:7px; }}
  .eo-legend .sw {{ width:10px; height:10px; border-radius:3px; display:block; }}
  .eo-legend .ln {{ width:16px; height:2px; border-radius:2px; display:block; position:relative; }}
  .eo-legend .ln::after {{ content:""; position:absolute; left:4px; top:-3px; width:8px; height:8px;
                          border-radius:50%; background:inherit; }}
  .st-key-chartcard details {{ border:none !important; margin-top:2px; }}
  .st-key-chartcard details summary {{ padding-left:0; padding-right:0; }}
  .st-key-chartcard [data-testid="stExpanderDetails"] {{ padding-left:0; padding-right:0; }}
  .st-key-chartcard details summary p {{ font-size:13px; color:{MUTED}; }}

  .eo-two {{ display:grid; grid-template-columns:1.15fr 1fr; gap:16px; margin-top:16px; align-items:stretch; }}
  .eo-cats {{ margin-top:18px; display:flex; flex-direction:column; gap:13px; }}
  .eo-cat {{ display:grid; grid-template-columns:120px 1fr 92px 40px; align-items:center; gap:12px; font-size:13.5px; }}
  .eo-cat .name {{ color:{INK}; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }}
  .eo-cat .track {{ height:8px; border-radius:99px; background:#f3f4f6; }}
  .eo-cat .fill {{ height:100%; border-radius:99px; background:{EXPENSE}; min-width:4px; }}
  .eo-cat .amt {{ text-align:right; color:{INK}; font-weight:600; font-variant-numeric:tabular-nums; white-space:nowrap; }}
  .eo-cat .pct {{ text-align:right; color:{MUTED}; font-variant-numeric:tabular-nums; }}

  .eo-notes {{ margin-top:18px; display:flex; flex-direction:column; gap:10px; }}
  .eo-note {{ display:flex; gap:12px; align-items:flex-start; padding:13px 14px; border-radius:12px;
             background:#fafbfc; border:1px solid rgba(11,11,11,.06); font-size:13.5px; color:#333; line-height:1.5; }}
  .eo-note .ic {{ flex:none; width:26px; height:26px; border-radius:8px; display:flex; align-items:center; justify-content:center; }}
  .eo-note.warn .ic {{ background:#fff4d6; color:#9a6700; }}
  .eo-note.tip .ic {{ background:#eef2ff; color:{ACCENT}; }}
  .eo-note.ok .ic {{ background:#e7f6ea; color:#006c10; }}
  .eo-note .tag {{ display:block; font-size:11.5px; font-weight:600; text-transform:uppercase; letter-spacing:.05em; color:{MUTED}; margin-bottom:2px; }}

  .eo-ai {{ margin-top:16px; font-size:14.5px; color:#333; line-height:1.65; }}
  .eo-error {{ margin-top:16px; padding:16px 18px; border-radius:12px; background:#fef3f2; border:1px solid #fecdca;
              color:#912018; font-size:14px; }}
  .eo-error .detail {{ font-size:12.5px; margin-top:6px; color:#b42318; opacity:.85; }}
  .eo-footer {{ margin-top:36px; text-align:center; font-size:12.5px; color:#8a8a8a; }}
  .eo-footer a {{ color:{MUTED}; text-decoration:none; border-bottom:1px solid #d5d5d5; }}

  @media (max-width: 900px) {{
    .eo-kpis {{ grid-template-columns:repeat(2,1fr); }}
    .eo-two, .eo-steps, .eo-format {{ grid-template-columns:1fr; }}
  }}
</style>
"""

ICON_WARN = '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 9v4m0 4h.01M10.3 3.9 1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0z"/></svg>'
ICON_TIP = '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M9 18h6m-5 3h4M12 3a6 6 0 0 0-3.5 10.9c.6.4 1 1.1 1 1.8V16h5v-.3c0-.7.4-1.4 1-1.8A6 6 0 0 0 12 3z"/></svg>'
ICON_OK = '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path d="M20 6 9 17l-5-5"/></svg>'
ICON_LOCK = '<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="4" y="11" width="16" height="10" rx="2"/><path d="M8 11V7a4 4 0 0 1 8 0v4"/></svg>'


def html_block(markup: str) -> None:
    """Render trusted HTML markup."""
    st.markdown(markup, unsafe_allow_html=True)


def localize_uploader(t: dict[str, str]) -> None:
    """Translate the file uploader's built-in labels.

    Streamlit hardcodes them in English, so the original text is hidden and the
    localized one is drawn with ``::after``.
    """
    zone = 'section[data-testid="stFileUploaderDropzone"]'
    instr = f'{zone} div[data-testid="stFileUploaderDropzoneInstructions"] > div'
    limit = t["limit"].format(mb=MAX_UPLOAD_MB)
    html_block(
        f"""<style>
  {instr} > span, {instr} > small, {zone} > button {{ font-size:0 !important; }}
  {instr} > span::after {{ content:"{t['drop']}"; font-size:14px; font-weight:500; color:{INK}; }}
  {instr} > small::after {{ content:"{limit}"; font-size:12.5px; }}
  {zone} > button::after {{ content:"{t['browse']}"; font-size:14px; }}
</style>"""
    )


# --------------------------------------------------------------------------- #
# Components
# --------------------------------------------------------------------------- #
def kpis(totals: dict[str, Any], months: int, t: dict[str, str], lang: str) -> str:
    """Return the KPI row: expenses, income, balance and savings rate."""
    spend, income, balance = totals["total_spend"], totals["total_incomes"], totals["balance"]
    eur = "<small>€</small>"
    period = t["month_1"] if months == 1 else t["months"].format(n=months)

    sign = "+" if balance > 0 else ""
    bal_foot = (
        f'<div class="foot good">▲ {t["saving"]}</div>'
        if balance >= 0
        else f'<div class="foot bad">▼ {t["overspending"]}</div>'
    )
    if income > 0:
        rate = balance / income * 100
        rate_val = f"{fmt(rate, lang, 0)}<small>%</small>"
        meter = f'<div class="eo-meter"><i style="width:{min(max(rate, 0), 100):.1f}%"></i></div>'
        rate_foot = f'<div class="foot">{t["of_income"]}</div>'
    else:
        rate_val, meter, rate_foot = "—", "", f'<div class="foot">{t["no_income"]}</div>'

    avg_median = t["avg_median"].format(
        avg=fmt(totals["avg_transaction"], lang), median=fmt(totals["median_transaction"], lang)
    )
    return f"""<div class="eo-kpis">
  <div class="eo-card eo-kpi"><div class="lab"><i class="key" style="background:{EXPENSE}"></i>{t["expenses"]}</div>
    <div class="val">{fmt(spend, lang)}{eur}</div><div class="foot">{avg_median}</div></div>
  <div class="eo-card eo-kpi"><div class="lab"><i class="key" style="background:{INCOME}"></i>{t["incomes"]}</div>
    <div class="val">{fmt(income, lang)}{eur}</div><div class="foot">{period}</div></div>
  <div class="eo-card eo-kpi"><div class="lab"><i class="key" style="background:{BALANCE}"></i>{t["balance"]}</div>
    <div class="val">{sign}{fmt(balance, lang)}{eur}</div>{bal_foot}</div>
  <div class="eo-card eo-kpi"><div class="lab">{t["savings"]}</div>
    <div class="val">{rate_val}</div>{meter}{rate_foot}</div>
</div>"""


def monthly_chart(monthly: list[dict[str, Any]], t: dict[str, str], lang: str) -> alt.LayerChart:
    """Grouped income/expense bars per month with the balance as a line on the same € axis."""
    df = pd.DataFrame(monthly)
    df["label"] = [month_label(m, lang) for m in df["month"]]
    order = list(df["label"])
    long = df.melt(
        id_vars=["label"], value_vars=["incomes", "expenses"], var_name="type", value_name="value"
    )
    long["type"] = long["type"].map({"incomes": t["incomes"], "expenses": t["expenses"]})

    # Keep bars thin (<= 24px) whatever the number of months: the band narrows
    # as a fraction of each month's slot instead of filling it.
    slot = 1060 / max(len(df), 1)
    padding = min(max(1 - 50 / slot, 0.2), 0.9)
    x = alt.X(
        "label:N",
        sort=order,
        title=None,
        scale=alt.Scale(paddingInner=padding, paddingOuter=padding / 2),
        axis=alt.Axis(labelAngle=0, labelPadding=10, domainColor=AXIS, ticks=False),
    )
    y_axis = alt.Axis(
        format=",.0f", tickCount=5, gridColor=GRID, domain=False, ticks=False, labelPadding=8
    )
    money = ",.2f"

    bars = (
        alt.Chart(long)
        .mark_bar(cornerRadiusTopLeft=4, cornerRadiusTopRight=4)
        .encode(
            x=x,
            xOffset=alt.XOffset(
                "type:N", sort=[t["incomes"], t["expenses"]], scale=alt.Scale(paddingInner=0.08)
            ),
            y=alt.Y("value:Q", title=None, axis=y_axis),
            color=alt.Color(
                "type:N",
                scale=alt.Scale(domain=[t["incomes"], t["expenses"]], range=[INCOME, EXPENSE]),
                legend=None,
            ),
            tooltip=[
                alt.Tooltip("label:N", title=t["month"]),
                alt.Tooltip("type:N", title=" "),
                alt.Tooltip("value:Q", title="€", format=money),
            ],
        )
    )
    base = alt.Chart(df).encode(x=x, y="balance:Q")
    line = base.mark_line(color=BALANCE, strokeWidth=2, strokeCap="round", strokeJoin="round")
    points = base.mark_circle(
        size=90, color=BALANCE, opacity=1, stroke="#fff", strokeWidth=2
    ).encode(
        tooltip=[
            alt.Tooltip("label:N", title=t["month"]),
            alt.Tooltip("balance:Q", title=t["balance"], format=money),
        ]
    )
    chart: alt.LayerChart = (
        alt.layer(bars, line, points)
        .properties(height=290)
        .configure(
            font="Inter",
            locale={
                "number": {
                    "decimal": "," if lang == "es" else ".",
                    "thousands": "." if lang == "es" else ",",
                    "grouping": [3],
                    "currency": ["", " €"],
                }
            },
        )
        .configure_view(stroke=None)
        .configure_axis(labelColor=MUTED, labelFontSize=12, labelFont="Inter")
    )
    return chart


def monthly_table(monthly: list[dict[str, Any]], t: dict[str, str], lang: str) -> str:
    """HTML table view of the monthly numbers (the chart's accessible fallback)."""
    rows = "".join(
        f'<tr><td>{month_label(m["month"], lang)}</td><td class="num">{fmt(m["incomes"], lang)} €</td>'
        f'<td class="num">{fmt(m["expenses"], lang)} €</td><td class="num">{fmt(m["balance"], lang)} €</td></tr>'
        for m in monthly
    )
    return (
        f'<table class="eo-tbl"><tr><th>{t["month"]}</th><th class="num">{t["incomes"]}</th>'
        f'<th class="num">{t["expenses"]}</th><th class="num">{t["balance"]}</th></tr>{rows}</table>'
    )


def categories(breakdown: list[dict[str, Any]], t: dict[str, str], lang: str) -> str:
    """Ranked spending bars; the tail beyond MAX_CATEGORIES folds into "Other"."""
    head = [c for c in breakdown if c["category"] != "other"][: MAX_CATEGORIES - 1]
    rest = [c for c in breakdown if c not in head]
    rows = [(cat_label(c["category"], lang), c["amount"], c["share"]) for c in head]
    if rest:
        rows.append((t["other"], sum(c["amount"] for c in rest), sum(c["share"] for c in rest)))
    top = max((share for _, _, share in rows), default=1) or 1
    items = "".join(
        f'<div class="eo-cat"><span class="name">{html.escape(name)}</span>'
        f'<div class="track"><div class="fill" style="width:{share / top * 100:.1f}%"></div></div>'
        f'<span class="amt">{fmt(amount, lang)} €</span><span class="pct">{share * 100:.0f}%</span></div>'
        for name, amount, share in rows
    )
    return (
        f'<div class="eo-card"><div class="eo-h">{t["by_category"]}</div>'
        f'<div class="eo-sub">{t["by_category_sub"]}</div><div class="eo-cats">{items}</div></div>'
    )


def insights(anomalies: list[str], recommendations: list[str], t: dict[str, str]) -> str:
    """Alerts (status: warning, icon + label) and tips, never color alone."""
    notes = [
        f'<div class="eo-note warn"><span class="ic">{ICON_WARN}</span><div>'
        f'<span class="tag">{t["anomaly_tag"]}</span>{html.escape(a)}</div></div>'
        for a in anomalies[:5]
    ] + [
        f'<div class="eo-note tip"><span class="ic">{ICON_TIP}</span><div>'
        f'<span class="tag">{t["rec_tag"]}</span>{html.escape(r)}</div></div>'
        for r in recommendations
    ]
    if not notes:
        notes = [
            f'<div class="eo-note ok"><span class="ic">{ICON_OK}</span><div>{t["all_good"]}</div></div>'
        ]
    return (
        f'<div class="eo-card"><div class="eo-h">{t["insights"]}</div>'
        f'<div class="eo-sub">{t["insights_sub"]}</div><div class="eo-notes">{"".join(notes)}</div></div>'
    )


def empty_state(t: dict[str, str], lang: str) -> None:
    """Landing content shown before any statement is loaded."""
    steps = "".join(
        f'<div class="eo-step"><div class="n">{i}</div><div class="t">{t[f"step{i}_t"]}</div>'
        f'<div class="b">{t[f"step{i}_b"]}</div></div>'
        for i in (1, 2, 3)
    )
    sample = pd.read_csv(TEMPLATES[lang], dtype=str).head(4)
    cols = list(sample.columns)
    head = "".join(
        f'<th class="{"num" if c in ("importe", "amount") else ""}">{c}</th>' for c in cols
    )
    body = "".join(
        "<tr>"
        + "".join(
            f'<td class="{"num" if c in ("importe", "amount") else ""}">{html.escape(str(r[c]))}</td>'
            for c in cols
        )
        + "</tr>"
        for _, r in sample.iterrows()
    )
    html_block(
        f"""<div class="eo-card eo-hero">
  <h1>{t["hero_title"]}</h1>
  <p class="lead">{t["hero_body"]}</p>
  <div class="eo-steps">{steps}</div>
</div>
<div class="eo-card eo-format">
  <div><div class="eo-h">{t["format_title"]}</div><p>{t["format_body"]}</p></div>
  <table class="eo-tbl"><tr>{head}</tr>{body}</table>
</div>"""
    )


def results(data: dict[str, Any], t: dict[str, str], lang: str) -> None:
    """Render the dashboard for one analysis response."""
    totals, hs, monthly = data["totals"], data["human_summary"], data["monthly_balance"]
    period = ""
    if monthly:
        first, last = month_label(monthly[0]["month"], lang), month_label(
            monthly[-1]["month"], lang
        )
        period = first if first == last else f"{first} – {last}"
    meta = " · ".join(x for x in (period, t["tx_count"].format(n=hs["transactions"])) if x)

    html_block(
        f'<div class="eo-overview"><span class="t">{t["overview"]}</span><span class="meta">{meta}</span></div>'
        f'<div class="eo-summary">{html.escape(hs["message"])}</div>'
        + kpis(totals, len(monthly), t, lang)
        + '<div style="height:16px"></div>'
    )

    if monthly:
        # The inner container makes Streamlit size the chart to the padded card width.
        with st.container(key="chartcard"), st.container():
            legend = (
                f'<div class="eo-legend"><span><i class="sw" style="background:{INCOME}"></i>{t["incomes"]}</span>'
                f'<span><i class="sw" style="background:{EXPENSE}"></i>{t["expenses"]}</span>'
                f'<span><i class="ln" style="background:{BALANCE}"></i>{t["balance"]}</span></div>'
            )
            html_block(
                f'<div class="eo-h">{t["monthly"]}</div><div class="eo-sub">{t["monthly_sub"]}</div>{legend}'
            )
            st.altair_chart(monthly_chart(monthly, t, lang), use_container_width=True)  # type: ignore[call-overload]
            with st.expander(t["show_table"]):
                html_block(monthly_table(monthly, t, lang))

    html_block(
        '<div class="eo-two">'
        + (categories(data["category_breakdown"], t, lang) if data["category_breakdown"] else "")
        + insights(data.get("anomalies") or [], data.get("recommendations") or [], t)
        + "</div>"
    )

    if data.get("ai_enabled") and data.get("ai_summary"):
        html_block(
            f'<div class="eo-card" style="margin-top:16px"><div class="eo-h">{t["ai"]}</div>'
            f'<div class="eo-ai">{html.escape(data["ai_summary"])}</div></div>'
        )


# --------------------------------------------------------------------------- #
# App
# --------------------------------------------------------------------------- #
st.set_page_config(page_title="Expense Optimizer", page_icon="€", layout="wide")
html_block(CSS)

nav_l, nav_r = st.columns([3, 1], vertical_alignment="center")
with nav_r, st.container(key="langbox"):
    choice = st.radio("lang", ["Español", "English"], horizontal=True, label_visibility="collapsed")
lang = "es" if choice == "Español" else "en"
t = TEXTS[lang]
localize_uploader(t)
with nav_l:
    html_block(
        f'<div class="eo-nav"><div class="eo-logo">€</div><div><div class="eo-name">Expense Optimizer</div>'
        f'<div class="eo-tag">{t["tagline"]}</div></div></div>'
    )

if "use_sample" not in st.session_state:
    st.session_state.use_sample = False

with st.container(key="controls"):
    c_bank, c_file, c_actions = st.columns([3, 6, 3], gap="medium", vertical_alignment="top")
    with c_bank:
        html_block(f'<div class="eo-label">{t["bank"]}</div>')
        banks = fetch_banks(lang)
        bank = banks[st.selectbox(t["bank"], list(banks), label_visibility="collapsed")]
    with c_file:
        html_block(f'<div class="eo-label">{t["file"]}</div>')
        uploaded = st.file_uploader(t["file"], type=["csv", "xlsx"], label_visibility="collapsed")
    with c_actions, st.container(key="actions"):
        html_block('<div class="eo-label">&nbsp;</div>')
        if st.session_state.use_sample and not uploaded:
            if st.button(t["clear_sample"], use_container_width=True):
                st.session_state.use_sample = False
                st.rerun()
        elif st.button(t["try_sample"], type="primary", use_container_width=True):
            st.session_state.use_sample = True
            st.rerun()
        st.download_button(
            t["template"],
            data=TEMPLATES[lang].read_bytes(),
            file_name=f"expense-optimizer-{'plantilla' if lang == 'es' else 'template'}.csv",
            mime="text/csv",
            help=t["template_help"],
            use_container_width=True,
        )
    html_block(f'<div class="eo-privacy">{ICON_LOCK}{t["privacy"]}</div>')

source: tuple[str, bytes, str] | None = None
if uploaded is not None:
    source = (uploaded.name, uploaded.getvalue(), bank)
elif st.session_state.use_sample:
    source = (SAMPLE_FILE.name, SAMPLE_FILE.read_bytes(), "caixabank")
    html_block(
        f'<div style="margin-top:18px"><span class="eo-badge"><i></i>{t["sample_badge"]}</span></div>'
    )

if source is None:
    empty_state(t, lang)
else:
    with st.spinner(t["analyzing"]):
        data, error = analyze_bytes(source[0], source[1], lang, source[2])
    if error == "connection":
        # Don't keep a stale API address: probe again on the next interaction.
        resolve_api_base.clear()  # type: ignore[attr-defined]
        html_block(f'<div class="eo-error">{t["err_connection"].format(base=API_BASE)}</div>')
    elif error or data is None:
        html_block(
            f'<div class="eo-error"><b>{t["err_format"]}</b>'
            f'<div class="detail">{html.escape(str(error))}</div></div>'
        )
    else:
        results(data, t, lang)

html_block(
    f'<div class="eo-footer">Expense Optimizer · <a href="{REPO_URL}" target="_blank">{t["footer"]}</a></div>'
)
