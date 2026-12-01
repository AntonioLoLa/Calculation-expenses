"""FastAPI application exposing the health, banks and analyze endpoints."""

import logging

from fastapi import FastAPI, File, Form, HTTPException, UploadFile

from app.config import settings
from app.schemas import AnalyzeResponse
from app.services.ai import generate_ai_summary
from app.services.analytics import analyze
from app.services.bank_config import get_available_banks
from app.services.parser.factory import parse_file
from app.utils.hashing import sha256_bytes

logger = logging.getLogger("expense_optimizer")

app = FastAPI(title="Expense Optimizer API", version="1.0.0")


@app.get("/health")
def health() -> dict[str, str]:
    """Liveness probe used by Docker healthchecks."""
    return {"status": "ok"}


@app.get("/banks")
def get_banks() -> dict[str, list[dict[str, str]]]:
    """List the banks available for selection in the UI."""
    return {"banks": [{"key": key, "name": name} for key, name in get_available_banks()]}


@app.post("/analyze", response_model=AnalyzeResponse)
async def analyze_expenses(
    file: UploadFile = File(...),
    lang: str = Form("es"),
    bank: str = Form("caixabank"),
) -> AnalyzeResponse:
    """Parse an uploaded statement and return insights, in Spanish or English."""
    content = await file.read()

    if len(content) > settings.max_upload_mb * 1024 * 1024:
        raise HTTPException(status_code=413, detail="File too large")

    try:
        df = parse_file(file.filename or "", content, bank=bank)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    result = analyze(df, lang=lang, bank=bank)
    df_enriched = result.pop("df_enriched")

    ai_summary = None
    ai_enabled = False
    if settings.ai_enabled:
        try:
            ai_summary = await generate_ai_summary(df_enriched, lang)
            ai_enabled = True
        except Exception:  # AI is best-effort; never fail the request because of it.
            logger.warning("AI summary generation failed", exc_info=True)

    return AnalyzeResponse(
        file_hash=sha256_bytes(content),
        rows=len(df),
        totals=result["totals"],
        category_breakdown=result["category_breakdown"],
        monthly_balance=result["monthly_balance"],
        human_summary=result["human_summary"],
        anomalies=result["anomalies"],
        recommendations=result["recommendations"],
        ai_summary=ai_summary,
        ai_enabled=ai_enabled,
    )
