from __future__ import annotations

import re
import httpx
import pandas as pd


# Config
OLLAMA_URL = "http://host.docker.internal:11434/api/generate"
MODEL_NAME = "llama3.1:8b"


# Prompt templates
PROMPT_TEMPLATES = {
    "es": """
DEBES escribir toda la respuesta en ESPAÑOL.

Eres un asesor financiero para personas no técnicas.
Escribe:
- Un resumen claro y cercano (2–3 frases)
- 3–5 recomendaciones prácticas y realistas

Reglas:
- No inventes números
- No uses lenguaje técnico
- No menciones JSON ni datos en bruto
- Explica como si fuera para una persona mayor

Datos de gastos:
{stats}
""",
    "en": """
You MUST write the entire response in ENGLISH.

You are a financial assistant for non-technical users.
Write:
- A short, friendly summary (2–3 sentences)
- 3–5 clear, practical recommendations

Rules:
- Do NOT invent numbers
- Do NOT use technical language
- Do NOT mention raw data or JSON

Expense data:
{stats}
""",
}


# Compact stats for the LLM
def _compact_stats(df: pd.DataFrame) -> dict:
    """
    Builds a minimal, human-oriented summary of expenses
    to be sent to the LLM.
    """
    amounts = df["amount"].abs()
    total = float(amounts.sum())

    by_category = (
        df.assign(amount=amounts)
        .groupby("category")["amount"]
        .sum()
        .sort_values(ascending=False)
    )

    return {
        "total_spend": round(total, 2),
        "rows": int(len(df)),
        "categories": {
            category: {
                "amount": round(float(value), 2),
                "share": round(float(value / total), 3) if total else 0,
            }
            for category, value in by_category.items()
        },
        "monthly_spend": (
            df.assign(amount=amounts)
            .groupby("month")["amount"]
            .sum()
            .round(2)
            .to_dict()
        ),
    }


# Prompt builder
def _build_prompt(stats: dict, lang: str) -> str:
    template = PROMPT_TEMPLATES.get(lang, PROMPT_TEMPLATES["es"])
    return template.format(stats=stats)


# LLM output cleaner
def _clean_llm_text(text: str) -> str:
    if not text:
        return ""

    text = text.replace("′", "'").replace("∗", "*")
    text = text.replace("\n", " ")
    text = re.sub(r"\s{2,}", " ", text)
    text = re.sub(r"\*{2,}", "", text)

    return text.strip()


# Main AI entrypoint
async def generate_ai_summary(
    df_enriched: pd.DataFrame,
    lang: str = "es",
) -> str:
    """
    Generates a human-friendly AI summary of expenses.
    Raises an exception if the AI response is malformed.
    """
    prompt = _build_prompt(
        stats=_compact_stats(df_enriched),
        lang=lang,
    )

    payload = {
        "model": MODEL_NAME,
        "prompt": prompt,
        "stream": False,
    }

    timeout = httpx.Timeout(60.0, connect=5.0)

    async with httpx.AsyncClient(timeout=timeout) as client:
        response = await client.post(OLLAMA_URL, json=payload)
        response.raise_for_status()
        raw_text = response.json().get("response", "")

    cleaned = _clean_llm_text(raw_text)

    # Safety net: disable AI if output looks broken
    if len(cleaned) < 50 or cleaned.count(" ") < 5:
        raise ValueError("AI response malformed")

    return cleaned
