# Expense Optimizer

[![CI](https://github.com/AntonioLoLa/expense-optimizer/actions/workflows/ci.yml/badge.svg)](https://github.com/AntonioLoLa/expense-optimizer/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Python 3.10–3.12](https://img.shields.io/badge/python-3.10%E2%80%933.12-3776AB.svg)](pyproject.toml)
[![Code style: black](https://img.shields.io/badge/code%20style-black-000000.svg)](https://github.com/psf/black)

**Drop in a raw bank statement and see in seconds where your money goes, how it
moves month to month and what you could cut, in Spanish or English.**

![Expense Optimizer dashboard analyzing the bundled sample statement](docs/img/dashboard-en.png)

<sub>Screenshot generated from the synthetic `data/expenses_sample.csv`. No real
banking data appears in this repo. [Spanish version](docs/img/dashboard-es.png) · [Landing page](docs/img/landing-en.png).</sub>

It's a complete, small full-stack app, not a notebook. It has a **FastAPI**
service that detects the bank format, normalizes and categorizes transactions, and
a **Streamlit** dashboard that talks to it over HTTP. Both run with Docker
Compose and are covered by tests, strict typing and CI.

```bash
git clone https://github.com/AntonioLoLa/expense-optimizer.git
cd expense-optimizer
docker compose up --build        # UI → http://localhost:8501 · API → http://localhost:8000/docs
```

Then click **Try with sample data**, or upload your own statement. If your bank isn't
listed, use **Download template** and fill it in (`date, description, amount`).

---

## The problem

Bank exports are messy in ways that quietly break naive analysis:

- **Signs lie.** A `BIZUM RECIBIDO` or a payroll transfer can appear with the
  wrong sign depending on the bank. Amounts are corrected from **description
  keywords** (per bank), not just trusted from the file.
- **Formats differ.** `1.400,94EUR` vs `1400.94`, `;` vs `,`, `Concepto` vs
  `description`. The parser **auto-detects** the bank format and falls back to a
  generic CSV/XLSX reader that accepts common column aliases.
- **"Unusual" isn't "big".** Rent is your largest expense every month, but it's
  not an anomaly. Charges that **recur across months** with the same description
  and amount are excluded from anomaly detection.
- **It must stay fast.** Categorization and sign correction use **one compiled
  regex per rule over the whole column**, with no `DataFrame.apply(axis=1)` loops
  on the hot path.

## What you get

- **Totals:** spend, income, balance, average and median expense.
- **Category breakdown:** groceries, rent, transport, restaurants,
  subscriptions, utilities, health, shopping, entertainment…
- **Monthly evolution:** income vs. expenses per month with the balance line.
- **Insights:** one-off anomalies and spending-concentration recommendations.
- **Zero-friction start:** one-click sample data, a downloadable CSV template and a
  landing page that explains the expected format.
- **Bilingual:** Spanish and English across UI, API messages and number formatting
  (`3.617,58 €` vs `3,617.58 €`).
- **Optional AI summary:** a plain-language summary from a **local**
  [Ollama](https://ollama.com) model. It's off by default and only aggregated stats
  are sent, never raw transactions.

## Limitations

- **Keyword-based categorization.** It's transparent and easy to tune, but it misses
  merchants that aren't in the rules (they land in *Other*). No ML classifier yet.
- **One bank-specific parser.** CaixaBank has a dedicated parser. BBVA, Santander
  and ING share the generic CSV/XLSX path with their own keyword sets.
- **Simple anomaly rule.** An anomaly is a non-recurring expense above 3× the mean,
  which is a heuristic rather than a statistical model.
- **EUR only, no persistence.** Every upload is analyzed in memory and discarded.
  There are no accounts and no history across uploads.

> Educational/personal project. **Not financial advice.**

---

## How it works

```
                 ┌──────────────────────── FastAPI ─────────────────────────┐
 CSV / XLSX ──►  │ parser/factory  ──►  bank parser  ──►  analytics  ──►  AI │ ──► JSON
   upload        │ (detect format)    (normalize +       (categorize,  (opt.)│
                 │                     fix signs)         totals, monthly,   │
                 │                                        anomalies, tips)   │
                 └──────────────────────────────────────────────────────────┘
                                             ▲
                       Streamlit UI ── HTTP ─┘   (no backend imports)
```

- **`app/services/parser/`** is a `BankParser` interface plus a factory that picks the
  first parser whose `can_parse()` accepts the file. Every parser returns the same
  `date, amount, description` frame.
- **`app/services/bank_config.py`** holds each bank's income/expense keywords and
  category rules **as data**. Adding a bank usually means no code changes
  ([guide](docs/BANKS.md)).
- **`app/services/analytics.py`** computes totals, the breakdown, the monthly
  balance, anomalies and localized recommendations.
- **`ui/streamlit_app.py`** is a custom-styled dashboard that only knows the API's
  JSON contract, so UI and API deploy independently.

## Running it locally

**Docker:** `docker compose up --build` (or `make up`). A `.env` is optional. Copy
`.env.example` to change settings.

**Without Docker:**

```bash
python -m venv .venv && source .venv/bin/activate
make setup     # runtime + dev dependencies
make api       # terminal 1 → http://localhost:8000
make ui        # terminal 2 → http://localhost:8501
```

Run `make help` to list every task.

| Variable        | Default           | Description                              |
| --------------- | ----------------- | ---------------------------------------- |
| `AI_ENABLED`    | `false`           | Enable the optional Ollama summary       |
| `MAX_UPLOAD_MB` | `5`               | Max upload size (larger files get `413`) |
| `API_URL`       | `http://api:8000` | API base URL used by the Streamlit UI    |
| `OLLAMA_URL`    | `http://host.docker.internal:11434/api/generate` | Ollama endpoint (use `localhost` outside Docker) |

## API

Interactive docs are at `http://localhost:8000/docs`.

```bash
curl http://localhost:8000/banks

curl -X POST http://localhost:8000/analyze \
  -F "file=@data/expenses_sample.csv" -F "lang=en" -F "bank=caixabank"
```

`POST /analyze` returns `totals`, `category_breakdown`, `monthly_balance`,
`human_summary`, `anomalies`, `recommendations` and an optional `ai_summary`.

**Supported input:**

```text
# CaixaBank: semicolon-separated, European amounts
Concepto;Fecha;Importe;Saldo
NOMINA (TRF) ACME;25/03/2025;1.850,00EUR;3.420,15EUR

# Generic CSV/XLSX: date, amount, description (aliases: fecha, concepto, importe…)
date,amount,description
2025-03-03,-62.41,Mercadona
```

## Quality

```bash
make lint      # ruff (pydocstyle, bugbear, simplify…) + black --check + mypy (strict on app/)
make test      # pytest: parsers, keyword matching, analytics, API endpoints
make cov       # with coverage report
```

CI runs lint, tests on Python 3.10/3.11/3.12 and a **Docker smoke test** that
starts the stack, waits for both healthchecks and analyzes the sample statement.

## Project layout

```
app/
├── main.py              # FastAPI routes: /health, /banks, /analyze
├── config.py            # Settings from env / .env (pydantic-settings)
├── schemas.py           # Response models
└── services/
    ├── parser/          # BankParser interface, format detection, per-bank parsers
    ├── bank_config.py   # Keywords & category rules per bank (data, not code)
    ├── keywords.py      # Vectorized matching, sign correction, categorization
    ├── analytics.py     # Totals, breakdown, monthly balance, anomalies, tips
    └── ai.py            # Optional Ollama summary
ui/streamlit_app.py      # Dashboard (HTTP client of the API)
tests/                   # pytest suite
data/                    # Synthetic sample statement + CSV templates (ES/EN)
docs/                    # BANKS.md, FAQ.md, screenshots
```

**Stack:** Python · FastAPI · pandas · Pydantic · Streamlit · Altair · Docker ·
GitHub Actions · ruff · black · mypy · pytest

## Optional AI summary

1. Install [Ollama](https://ollama.com) and run `ollama pull llama3.1:8b`.
2. Set `AI_ENABLED=true` in `.env` and restart.

If Ollama is unreachable, the request still succeeds without the summary: it fails
fast (1 s) and then skips the AI call for a minute instead of slowing every request.

## Contributing & license

See [CONTRIBUTING.md](CONTRIBUTING.md) and the [FAQ](docs/FAQ.md). The code is under the
[MIT License](LICENSE). The sample statement is synthetic and free to reuse.

Built by **Antonio Lozano Larrubia**.
