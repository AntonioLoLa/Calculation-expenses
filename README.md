# Expense Optimizer

Turn a raw bank statement into clear insights: where your money goes, how it
evolves month to month, and a few practical recommendations — with an optional
local‑LLM summary on top.

The project is a small but complete full‑stack application: a **FastAPI** backend
that parses and analyzes statements, and a **Streamlit** front‑end that visualizes
the results.

> **Disclaimer** — Educational/personal project. It is **not** financial advice.
> Always verify the numbers yourself.

---

## Features

- **Multi‑bank parsing** — CaixaBank's semicolon/EUR format out of the box, plus a
  generic CSV/XLSX fallback for any other bank.
- **European format handling** — thousands separators, comma decimals and `EUR`/`€`
  symbols are normalized automatically.
- **Keyword‑based income detection** — `BIZUM RECIBIDO`, `NÓMINA`, etc. are treated
  as income regardless of the sign in the file; `BIZUM ENVIADO` and similar as expenses.
- **Automatic categorization** — groceries, transport, restaurants, subscriptions,
  utilities, health, shopping, entertainment, services…
- **Analytics** — totals, per‑category breakdown, monthly income/expense/balance,
  anomaly detection and concentration recommendations.
- **Interactive charts** — category and monthly Altair charts in a clean UI.
- **Bilingual** — Spanish and English across UI, API messages and recommendations.
- **Optional AI summary** — a friendly natural‑language summary via a local
  [Ollama](https://ollama.ai) model. Disabled by default; the app works fully without it.

---

## Architecture

```
CSV/XLSX upload → parser (bank detection + normalization + sign correction)
               → analytics (categorization, totals, monthly, anomalies)
               → optional AI summary → JSON response → Streamlit UI
```

- **Backend (FastAPI)** — `/health`, `/banks`, `/analyze`. Parsing and analytics are
  fully vectorized with pandas (no per‑row Python loops on the hot path).
- **Frontend (Streamlit)** — talks to the API over HTTP only; it does not import the
  backend package, so it can run locally or in Docker independently.

### Project structure

```
expense-optimizer/
├── app/                      # FastAPI backend
│   ├── main.py               # API routes
│   ├── config.py             # Settings (pydantic-settings)
│   ├── schemas.py            # Response models
│   ├── services/
│   │   ├── bank_config.py    # Per-bank keywords & category rules
│   │   ├── keywords.py       # Vectorized keyword matching & sign correction
│   │   ├── analytics.py      # Totals, breakdowns, anomalies, recommendations
│   │   ├── ai.py             # Optional Ollama summary
│   │   └── parser/
│   │       ├── base.py       # Parser interface
│   │       ├── factory.py    # Format detection / dispatch
│   │       └── bank/         # CaixaBank + generic CSV/XLSX parsers
│   └── utils/hashing.py
├── ui/streamlit_app.py       # Frontend
├── tests/                    # pytest suite
├── data/expenses_sample.csv  # Realistic sample statement
├── docs/                     # BANKS.md, FAQ.md
├── .streamlit/config.toml    # UI theme
├── Dockerfile · docker-compose.yml · requirements.txt · pyproject.toml
```

---

## Quick start (Docker)

```bash
cp .env.example .env          # optional: tweak settings
docker-compose up --build
```

- UI:  http://localhost:8501
- API: http://localhost:8000  (interactive docs at `/docs`)

The UI waits for the API healthcheck before starting and reaches it via the
internal Docker network (`API_URL=http://api:8000`).

## Run locally (without Docker)

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# Terminal 1 — API
uvicorn app.main:app --reload

# Terminal 2 — UI (defaults to http://localhost:8000)
streamlit run ui/streamlit_app.py
```

Upload `data/expenses_sample.csv` (select **CaixaBank**) to see it in action.

---

## API

```bash
# Available banks
curl http://localhost:8000/banks

# Analyze a statement
curl -X POST http://localhost:8000/analyze \
  -F "file=@data/expenses_sample.csv" \
  -F "lang=es" \
  -F "bank=caixabank"
```

`/analyze` returns totals, `category_breakdown`, `monthly_balance`, a human summary,
`anomalies`, `recommendations`, and (if enabled) an `ai_summary`.

---

## Supported input

**CaixaBank CSV** — semicolon‑separated, European amounts:

```
Concepto;Fecha;Importe;Saldo
NOMINA (TRF) ACME;25/03/2025;1.850,00EUR;3.420,15EUR
MERCADONA C/AGER;03/03/2025;-62,41EUR;2.637,74EUR
```

**Generic CSV/XLSX** — `date,amount,description` (aliases like `fecha`, `concepto`,
`importe` are also accepted):

```
date,amount,description
2025-03-25,1850.00,Nomina mensual
2025-03-03,-62.41,Mercadona
```

See [docs/BANKS.md](docs/BANKS.md) to add a new bank or tune categories — it's just
data in `app/services/bank_config.py`, no code changes required.

---

## Optional AI summary

1. Install [Ollama](https://ollama.ai) and pull a model: `ollama pull llama3.1:8b`
2. Set `AI_ENABLED=true` in `.env` and restart.

The summary is best‑effort: only aggregated stats are sent (never raw transactions),
and if Ollama is unavailable the request still succeeds without it.

---

## Tests

```bash
pip install -r requirements.txt
pytest
```

Covers keyword matching and sign correction, both parsers, the analytics engine and
the API endpoints.

---

## Configuration (`.env`)

| Variable        | Default                | Description                                  |
| --------------- | ---------------------- | -------------------------------------------- |
| `AI_ENABLED`    | `false`                | Enable the optional Ollama summary           |
| `MAX_UPLOAD_MB` | `5`                    | Max upload size (the API rejects larger)     |
| `API_URL`       | `http://api:8000`      | API base URL used by the Streamlit UI        |

---

## Author

**Antonio Lozano Larrubia** — full‑stack development, data processing and practical
AI applications.
