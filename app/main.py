from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.responses import JSONResponse

from app.config import settings
from app.utils.hashing import sha256_bytes
from app.schemas import AnalyzeResponse
from app.services.analytics import analyze
from app.services.ai import generate_ai_summary
from app.services.parser.factory import parse_file
from app.services.bank_config import get_available_banks

app = FastAPI(title="Expense Optimizer API", version="1.0.0")


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/banks")
def get_banks():
    """Get available banks for selection."""
    banks = get_available_banks()
    return {
        "banks": [{"key": key, "name": name} for key, name in banks]
    }


@app.post("/analyze", response_model=AnalyzeResponse)
async def analyze_expenses(
    file: UploadFile = File(...),
    lang: str = Form("es"),
    bank: str = Form("caixabank"),
):
    content = await file.read()

    if len(content) > settings.max_upload_mb * 1024 * 1024:
        raise HTTPException(status_code=413, detail="File too large")

    file_hash = sha256_bytes(content)

    df = parse_file(file.filename, content, bank=bank)

    base = analyze(df, lang=lang, bank=bank)
    df_enriched = base.pop("df_enriched")
    human_summary = base.pop("human_summary")

    ai_summary = None
    ai_enabled = False

    if settings.ai_enabled: 
        try:
            ai_summary = await generate_ai_summary(df_enriched, lang)
            ai_enabled = True
        except Exception:
            pass

    resp = AnalyzeResponse(
        file_hash=file_hash,
        rows=len(df),
        totals=base["totals"],
        category_breakdown=base["category_breakdown"],
        monthly_balance=base["monthly_balance"],
        human_summary=human_summary,
        ai_summary=ai_summary,
        ai_enabled=ai_enabled,
        currency_guess=None,
    )

    return JSONResponse(resp.model_dump())
