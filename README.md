# Expense Optimizer 💰

Expense Optimizer is a simple full-stack application that helps users understand and optimize their personal spending by analyzing bank transaction files (CSV or Excel).

The goal of the project is to transform raw bank data into clear insights, summaries, and practical recommendations, using both rule-based analytics and optional AI-powered explanations.

---

## 🚀 Features

- Upload bank statements in CSV or XLSX format
- Automatic parsing of European number formats (commas, EUR, etc.)
- Expense vs income detection based on transaction sign
- Category detection (groceries, transport, subscriptions, etc.)
- Monthly income, expenses, and balance overview
- Detection of unusually large expenses (anomalies)
- Simple spending recommendations
- Optional AI-generated human summary using a local LLM (Ollama)
- Multilingual support (English / Spanish)

---

## 🧱 Architecture

The project is split into three main components:

### Backend (FastAPI)
- Parses and validates uploaded files
- Normalizes dates, amounts, and descriptions
- Performs all expense analytics
- Exposes a REST API endpoint (`/analyze`)

### Frontend (Streamlit)
- Simple and friendly user interface
- File upload and language selection
- Displays totals, charts, summaries, and recommendations

### AI Service (Optional)
- Generates a natural language explanation of spending
- Uses a local LLM via Ollama
- Completely optional and safely isolated

---

## 📁 Project Structure

├── app/
│ ├── main.py # FastAPI entrypoint
│ ├── config.py # App configuration
│ ├── schemas.py # API response models
│ ├── services/
│ │ ├── analytics.py # Core expense analysis logic
│ │ ├── ai.py # AI summary generation
│ │ └── parser/
│ │ └── factory.py # CSV / XLSX parsing & normalization
│ └── utils/
│ └── hashing.py # File hashing utilities
├── ui/
│ └── streamlit_app.py # Streamlit frontend
├── docker-compose.yml
└── README.md



---

## 🧮 How Expense Calculation Works

- Transactions with **negative amounts** are treated as expenses
- Transactions with **positive amounts** are treated as income
- Amounts are normalized to floats (EU formats supported)
- Categories are inferred from transaction descriptions
- Monthly summaries are calculated from transaction dates

No transactions are excluded by default.

---

## 🧠 AI Summary (Optional)

If enabled, the system sends a compact, anonymized summary of expenses to a local LLM via Ollama.

The AI:
- Explains spending in simple language
- Suggests practical improvements
- Never invents numbers
- Does not expose raw transaction data

If the AI response is invalid or unavailable, the system automatically disables it.

---

## 🛠️ How to Run

### Requirements
- Docker & Docker Compose
- (Optional) Ollama running locally

### Start the application

docker-compose up --build


- Backend API: `http://localhost:8000`
- Frontend UI: `http://localhost:8501`

---

## 🌍 Supported Languages

- English
- Spanish

---

## ⚠️ Disclaimer

This project is for educational and personal use only.
It is **not** a financial advisory 

## 👤 Author

**Antonio Lozano Larrubia**
Software Developer with a strong interest in backend development, data processing, and practical AI applications.

This project was built as a personal initiative to explore:
- Real-world data parsing and normalization 
- Backend API design with FastAPI
- User-focused analytics and visualization
- Integration of local LLMs for explainable insights

GitHub: https://github.com/AntonioLoLa

