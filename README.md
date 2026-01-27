# 💰 Expense Optimizer

> Analyze your bank statements with AI-powered insights. Understand where your money goes and get smart recommendations.

A full-stack application that transforms raw bank data into clear insights, summaries, and practical recommendations using rule-based analytics and optional AI-powered explanations.

---

## 🚀 Features

✅ **Multi-Bank Support** - CaixaBank, BBVA, Santander, ING, or generic formats
✅ **Smart Parsing** - Automatic European number format handling (commas, EUR, decimals)
✅ **Income Detection** - Intelligent identification of inflows using bank-specific keywords
✅ **Smart Categorization** - Auto-categorizes expenses (groceries, transport, restaurants, shopping, etc.)
✅ **Monthly Analytics** - Income, expenses, and balance breakdown by month
✅ **Anomaly Detection** - Identifies unusually large transactions
✅ **AI Insights** - Optional natural language summaries via Ollama (local LLM)
✅ **Bilingual** - English & Spanish support
✅ **File Support** - CSV and Excel (XLSX) formats
✅ **API & UI** - REST API + Streamlit web interface

---

## 🏗️ Architecture

### Backend (FastAPI)
- RESTful API for file analysis (`/analyze`, `/banks`)
- Intelligent CSV/XLSX parser with bank-specific rules
- Expense analytics engine with categorization
- Optional AI summary generation
- Configurable for multiple banks

### Frontend (Streamlit)
- Clean, intuitive web UI
- Bank selection dropdown
- Real-time file upload and analysis
- Interactive charts and summaries
- Language selector (EN/ES)

### Data Pipeline
```
CSV/XLSX Upload → Bank Detection → Format Normalization → 
Sign Correction → Categorization → Analytics → AI Summary
```

---

## 📁 Project Structure

```
expense-optimizer/
├── app/
│   ├── main.py                    # FastAPI app
│   ├── config.py                  # Settings
│   ├── schemas.py                 # API models
│   ├── services/
│   │   ├── bank_config.py        # Bank configs (NEW!)
│   │   ├── analytics.py          # Expense analysis
│   │   ├── ai.py                 # AI summaries
│   │   ├── parser.py             # Generic parser
│   │   └── parser/
│   │       ├── factory.py        # Parser factory
│   │       └── bank/
│   │           ├── caixabank.py
│   │           └── generic_csv.py
│   └── utils/
│       └── hashing.py            # File hashing
├── ui/
│   └── streamlit_app.py          # Frontend
├── tests/
│   ├── test_analyze.py           # Unit tests
│   └── test_fix.py               # Manual testing script
├── docs/
│   ├── BANKS.md                  # Bank documentation
│   └── FAQ.md                    # Troubleshooting guide
├── data/
│   └── expenses_sample.csv       # Sample data for testing
├── docker-compose.yml
├── Dockerfile
├── requirements.txt
├── .env                          # Configuration
└── README.md
```

---

## 💡 Key Improvements Made

### ✨ Bank-Specific Keyword Recognition
Each bank has its own income/expense keywords. The system now correctly identifies:
- `BIZUM RECIBIDO` → Income (regardless of sign)
- `BIZUM ENVIADO` → Expense (regardless of sign)
- `NÓMINA` → Income
- `TRASPASO` → Configurable per bank
- And many more...

### 📊 Enhanced Categorization
Transactions are categorized into:
- 🏠 Rent
- 🛒 Groceries & Shopping
- 🚗 Transport
- 🍽️ Restaurants
- 📺 Subscriptions
- 💡 Utilities
- 🏥 Health
- 🎭 Entertainment
- 💇 Services
- And more...

### 🏦 Multi-Bank Support
Select your bank and get tailored analysis:
- **CaixaBank** (Spanish format, default)
- **BBVA**
- **Santander**
- **ING**
- **Generic** (for any other bank)

Add new banks by editing `app/services/bank_config.py`.

---

## ⚙️ Configuration

### Environment Variables (`.env`)

Copy `.env.example` to `.env` and configure as needed:

```bash
# Enable AI summaries (requires Ollama running)
AI_ENABLED=false

# Maximum upload size in MB
MAX_UPLOAD_MB=5

# API URL for Streamlit
API_URL="http://api:8000/analyze"
```

See `.env.example` for all available configuration options.

### Docker Setup
Already configured in `docker-compose.yml`:
- FastAPI backend on port 8000
- Streamlit UI on port 8501
- Optional Ollama on port 11434 (if you install Ollama locally)

---

## 🚀 Quick Start

### Prerequisites
- Docker & Docker Compose
- (Optional) Ollama for AI features

### Run the Application

```bash
# Clone and navigate to the project
cd expense-optimizer

# Start all services (RECOMMENDED)
docker-compose up --build

# Access the app
# 🌐 UI: http://localhost:8501
# 🔌 API: http://localhost:8000
```

**Note:** The application is designed to run with Docker Compose. Both API and UI services communicate via the internal Docker network.

### Troubleshooting Connection Issues

If you see `ConnectionError: Failed to resolve 'api'`, the Streamlit container cannot reach the API container. Solutions:

1. **Make sure Docker Compose is running:**
   ```bash
   docker-compose ps  # Check if both api and ui are UP
   ```

2. **Rebuild if having issues:**
   ```bash
   docker-compose down
   docker-compose up --build
   ```

3. **Check logs:**
   ```bash
   docker-compose logs api      # API logs
   docker-compose logs ui       # Streamlit logs
   ```

### Using the API Directly

```bash
curl -X POST http://localhost:8000/analyze \
  -F "file=@statement.csv" \
  -F "lang=es" \
  -F "bank=caixabank"
```

### Get Available Banks

```bash
curl http://localhost:8000/banks
```

---

## 📊 Data Processing Logic

### Income vs Expense Detection
1. **Parse amount** and normalize European format
2. **Check keywords** for income/expense (bank-specific)
3. **Correct sign** if needed:
   - Income keywords → Always positive
   - Expense keywords → Always negative
   - Sign follows keyword rule, not original sign

### Categorization
Transactions are categorized using keyword matching:
```python
If description contains "uber" OR "renfe" → Transport
If description contains "mercadona" OR "carrefour" → Groceries
If description contains "netflix" OR "spotify" → Subscriptions
...
```

### Monthly Summary
- **Income**: Sum of all positive amounts by month
- **Expenses**: Sum of all negative amounts by month
- **Balance**: Income - Expenses

### Anomalies
Transactions **3x larger** than monthly average are flagged.

---

## 🤖 AI Features (Optional)

The application can generate natural language spending summaries and financial recommendations using a local AI model (Ollama).

### Setup

**Step 1: Install Ollama**

1. Download Ollama from https://ollama.ai
2. Install and run it on your machine
3. Download a model:
   ```bash
   ollama pull llama2       # ~4GB (recommended)
   # or
   ollama pull mistral      # ~5GB
   # or
   ollama pull llama3.1     # ~8GB
   ```

**Step 2: Enable in `.env`**

```bash
AI_ENABLED=true
```

**Step 3: Restart Docker**

```bash
docker-compose down
docker-compose up
```

### How It Works

When enabled, the AI will:
- Generate human-friendly spending summaries
- Suggest practical cost-cutting tips
- Never expose raw transaction data
- Gracefully disable if Ollama is unavailable

### Troubleshooting

- If AI doesn't work, make sure Ollama is running (`ollama serve`)
- Check logs: `docker-compose logs api`
- See [docs/FAQ.md](docs/FAQ.md) for more help

---

## 🧪 Testing

```bash
# Run all tests
docker-compose run api pytest tests/ -v

# Or locally (if dependencies installed)
pytest tests/ -v
```

Current test coverage: ✅ **Health check & API parsing**

---

## 📚 For Developers

### Adding a New Bank

1. Edit `app/services/bank_config.py`
2. Add entry under `BANK_CONFIGS`:

```python
"mybank": {
    "name": "My Bank",
    "income_keywords": ["ingreso", "transferencia recibida"],
    "expense_keywords": ["cargo", "pago"],
    "categories": {
        "rent": ["alquiler"],
        "groceries": ["supermercado"],
        ...
    },
},
```

3. Done! Bank appears in UI automatically.

See [docs/BANKS.md](docs/BANKS.md) for detailed bank configuration guide.

### Modifying Categories

Edit category rules in `app/services/bank_config.py`:
```python
"restaurants": ["restaurant", "bar", "cafe", "pizzeria", "kebab"],
"shopping": ["amazon", "zalando", "decathlon"],
```

---

## 🔒 Security & Privacy

- ✅ Files processed locally, never stored
- ✅ Data hashed for deduplication
- ✅ No personal data sent to AI (only summaries)
- ✅ Optional AI can be disabled
- ✅ Standard rate limiting and validation

---

## 📝 Supported File Formats

### CSV
- Delimiter: `;` (semicolon - European standard)
- Required columns: `Concepto`, `Fecha`, `Importe`
- Optional: `Saldo` (for validation)

### Excel
- `.xlsx` format
- Same column structure as CSV

### Example CSV
```
Concepto;Fecha;Importe;Saldo
BIZUM RECIBIDO;03/12/2025;17,66EUR;10.349,50EUR
MERCADONA C/AGER;09/12/2025;-25,62EUR;10.214,79EUR
```

---

## 🌍 Supported Languages

- 🇪🇸 Spanish (Español)
- 🇬🇧 English

UI, API messages, and recommendations support both languages.

---

## 📈 Performance

- Parse 1,600+ transactions: **< 1 second**
- Categorize all transactions: **< 1 second**
- Generate AI summary: **1-3 seconds** (depends on Ollama model)
- Full analysis: **< 5 seconds**

---

## ⚖️ License & Disclaimer

This project is for **educational and personal use only**.

⚠️ **NOT** financial advice. Use at your own risk.
- Always verify calculations manually
- Don't rely solely on this for financial decisions
- Consult a financial advisor for important matters

---

## 🤝 Contributing

Found a bug or want to add a bank? Feel free to:
1. Add bank config to `app/services/bank_config.py`
2. Suggest category improvements
3. Report parsing issues

---

## 👤 Author

**Antonio Lozano Larrubia**

Full Stack Developer passionate about:
- 🔧 Backend development (FastAPI, Python)
- 📊 Data processing & normalization
- 🤖 Practical AI applications
- 💰 Financial tech & analytics

**Project Goals:**
- Transform raw bank data into actionable insights
- Explore real-world data parsing challenges
- Demonstrate clean API design
- Integrate local LLMs for explainable AI

---

## 📞 Support

- 📖 Read [docs/BANKS.md](docs/BANKS.md) for bank configuration
- ❓ Check [docs/FAQ.md](docs/FAQ.md) for troubleshooting
- 🐳 Use `docker-compose logs` for debugging
- 🧪 Run `pytest` to verify the setup
- 📧 Check FastAPI docs at `http://localhost:8000/docs`

---

**Happy budgeting! 💸**

