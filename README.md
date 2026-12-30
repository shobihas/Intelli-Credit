# Intelli-Credit: AI Powered Corporate Credit Decisioning Platform

A full-stack AI platform that automates corporate credit appraisal and generates professional Credit Appraisal Memo (CAM) reports for loan decisioning.

## Screenshots

The company shown is made up.

| | |
|---|---|
| ![Risk score with the reasons for and against](docs/screenshots/risk-score.png) | ![Figures read from the uploaded PDF, in lakhs](docs/screenshots/financials.png) |
| ![Research findings with links to their sources](docs/screenshots/research.png) | ![The six LangGraph agents](docs/screenshots/ai-agents.png) |

## Architecture

```
User → React Dashboard → FastAPI Backend → PostgreSQL
                              ↓
         ┌──────────────────────────────────────┐
         │  Document Processing (PyMuPDF + OCR) │
         │  LLM Extraction (GPT-OSS 120B, Groq) │
         │  Financial Validation Engine          │
         │  Web Intelligence (SerpAPI + BS4)     │
         │  Promoter Risk Analysis               │
         │  ML Risk Scoring (Scikit-learn)       │
         │  SHAP Explainability                  │
         │  CAM Report Generator (python-docx)   │
         └──────────────────────────────────────┘
```

A detailed prompt for generating an architecture diagram image is in [docs/architecture-diagram-prompt.md](docs/architecture-diagram-prompt.md).

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Frontend | React.js, Tailwind CSS, Recharts |
| Backend | FastAPI (Python) |
| Document Processing | PyMuPDF, PaddleOCR |
| LLM | GPT-OSS 120B via Groq, with LangChain and LangGraph |
| Web Intelligence | SerpAPI (or DuckDuckGo without a key), BeautifulSoup |
| ML | Scikit-learn, SHAP |
| Database | PostgreSQL |
| Reports | python-docx |

## Quick Start

### Prerequisites

- Python 3.11+
- Node.js 18+
- PostgreSQL 14+
- Docker & Docker Compose (optional)

### Environment Variables

Create `backend/.env`:

```env
DATABASE_URL=postgresql://postgres:postgres@localhost:5432/intelli_credit
GROQ_API_KEY=your-groq-api-key
# Optional. Without it, web search uses DuckDuckGo
SERPAPI_API_KEY=your-serpapi-key
# Optional. Groq retires models, so change this if calls fail with "model does not exist"
GROQ_MODEL=openai/gpt-oss-120b

# Auth
JWT_SECRET_KEY=generate-a-long-random-string
ADMIN_EMAIL=admin@intelli-credit.local
ADMIN_PASSWORD=set-a-strong-password
```

### Option 1: Docker Compose (Recommended)

```bash
# Set API keys
export GROQ_API_KEY=your-key
export SERPAPI_API_KEY=your-key

# Start all services
docker compose up --build
```

- Frontend: http://localhost:3000
- Backend API: http://localhost:8000
- API Docs: http://localhost:8000/docs

### Option 2: Manual Setup

**Database:**
```bash
# Create PostgreSQL database
createdb intelli_credit
```

**Backend:**
```bash
cd backend
python -m venv venv
source venv/bin/activate  # Linux/Mac
pip install -r requirements.txt

# Train ML model
python -m app.ml.train_model

# Start server
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

**Frontend:**
```bash
cd frontend
npm install
npm run dev
```

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/companies` | Create a new company |
| GET | `/api/companies` | List all companies |
| POST | `/api/upload-documents` | Upload company documents |
| POST | `/api/extract-financial-data` | AI financial data extraction |
| POST | `/api/run-research-agent` | Run web research intelligence |
| POST | `/api/run-promoter-analysis` | Analyze promoter risk |
| POST | `/api/detect-early-warning` | Detect early warning signals |
| POST | `/api/calculate-risk-score` | ML credit risk scoring |
| GET | `/api/generate-cam-report` | Generate & download CAM report |

All endpoints above require a valid Bearer token (any authenticated Employee, Manager, or Tech Support account).

### Auth & User Management

| Method | Endpoint | Role | Description |
|--------|----------|------|-------------|
| POST | `/api/auth/login` | Public | Log in, returns a JWT |
| GET | `/api/auth/me` | Any | Current user's profile |
| GET | `/api/users` | Tech Support | List all accounts |
| POST | `/api/users` | Tech Support | Create a login (role + password) |
| PATCH | `/api/users/{id}` | Tech Support | Change role / active status |
| POST | `/api/users/{id}/reset-password` | Tech Support | Reset a user's password |

**Workflow:** there is no self-service sign-up — Tech Support creates every login directly (assigning role Employee or Manager) and can manage roles/credentials for any account afterward. On first startup, a bootstrap Tech Support account is created from `ADMIN_EMAIL`/`ADMIN_PASSWORD` — change its password immediately after logging in.

The backend also still exposes a Manager-approval workflow for registration requests (`POST /api/auth/register`, `GET /api/registration-requests`, `POST /api/registration-requests/{id}/decision`) and its dashboard at `/manager` — it's just not linked from any public page, since Tech Support is the only supported way to add someone today.

## System Workflow

1. **Document Upload** → Upload annual reports, financial statements, bank statements, GST returns
2. **Document Processing** → PyMuPDF text extraction + PaddleOCR for scanned pages (not yet tested on real scans)
3. **AI Financial Extraction** → GPT-OSS 120B via Groq extracts revenue, profit, assets, liabilities, ratios
4. **Financial Validation** → Cross-verify data across sources, detect discrepancies
5. **Research Intelligence** → Web search for litigation, regulatory issues, industry conditions
6. **Promoter Risk Analysis** → Web search on directors/promoters
7. **ML Risk Scoring** → The best of three models (currently logistic regression) predicts probability of default
8. **SHAP Explainability** → Transparent explanations of risk factors
9. **Decision Engine** → Approve/Reject/Conditional with loan limits and interest rates
10. **CAM Report** → Professional Word document with complete credit analysis

## ML Model

Three models are trained and only the best one is used (currently logistic regression):
- **Random Forest** classifier
- **Gradient Boosting** classifier
- **Logistic Regression** classifier

Features: revenue, profit margin, debt ratio, current ratio, GST filings, litigation flags, sector growth, promoter risk, years in business, interest coverage, revenue growth, cash flow status.

The best model is chosen by cross-validated AUC on the training split. The test split is only used for reporting.

**The training data is synthetic.** `generate_data.py` creates 2,000 made-up companies. The results below show how the method behaves, not how it would perform on real loans.

### Reject cutoff

Only about 8% of companies in the data default, so a model can be 92% accurate and still miss every defaulter. The cutoff is therefore chosen by cost, not by accuracy. It assumes a missed default costs 10 times as much as turning away a good loan (`MISSED_DEFAULT_COST` in `train_model.py`). That ratio is an assumption and should be replaced with real loss figures.

Logistic regression on the 400-company test split (31 defaulters), AUC 0.81:

| | Default 50% cutoff | Tuned 8.5% cutoff |
|---|---|---|
| Defaulters caught (recall) | 0 of 31 (0%) | 20 of 31 (65%) |
| Good loans rejected | 3 of 369 | 86 of 369 |
| Precision | 0% | 19% |
| Accuracy | 92% | 76% |

The app used to reject only at 60% risk or more, which the model almost never reaches. Most rejections at the new cutoff are good loans, so a person should review them. Full figures are in `backend/app/ml/plots/model_metrics.json`.

### One unit for every amount

Indian documents state amounts in rupees, thousands, lakhs, millions or crores. Every amount is converted to ₹ lakhs right after it is read, and the training data is in ₹ lakhs too (`app/services/units.py`). Before this, one healthy company scored 2% default risk with its revenue in crores and 100% with the same revenue in rupees.

Revenue is put on a log scale and every input is kept within the range seen in training, so a company is not rejected just for being larger than the training examples. If a document does not state its unit, amounts are read as plain rupees and a warning is shown.

### Long PDFs

Annual reports run to hundreds of pages, with the statements often after page 90. `app/services/statement_pages.py` finds the balance sheet, profit and loss and cash flow pages, prefers consolidated ones, and sends only those to the LLM. For these long documents, facts elsewhere in the report (such as auditor remarks or legal cases) are not read.

## Handling Missing Data

- Research findings are saved only with the web page they came from. If search returns nothing, the app says "No data found"; the LLM is not asked to fill the gap.
- A company with no borrowings line in its balance sheet is scored with a typical debt ratio, not as debt-free.
- Promoter names come only from the user or the uploaded documents, never from the LLM.
- A promoter with no evidence is "not assessed" and gets a neutral score, not a low-risk one.
- The ML score sets the final decision. The final agent sees that score and gives its own opinion; if the two differ, the case is marked for human review.

An LLM can still misread a real source, so check the linked pages before relying on a finding.

## Tests and Evaluation

```bash
cd backend
pip install pytest
python -m pytest tests                              # no API keys or database needed
python -m app.ml.train_model                        # retrains and rewrites model_metrics.json
python -m evals.run_extraction_eval --mode regex    # offline fallback extractor
python -m evals.run_extraction_eval --mode llm      # main LLM extractor, needs GROQ_API_KEY
python -m evals.run_extraction_eval --mode llm --reports DIR   # real annual reports
```

### Real annual reports

Nine consolidated figures from each of five FY 2023-24 annual reports (85 to 353 pages), checked against answers copied by hand. A figure counts as correct only if its unit is right too. The PDFs are not in the repo; their links are in `backend/evals/annual_reports.json`.

| Report | Pages | Unit | Before: first 15,000 characters, fallback | Now: fallback | Now: LLM |
|---|---|---|---|---|---|
| Precot | 163 | lakhs | 3 of 9 | 9 of 9 | 9 of 9 |
| Asian Paints | 272 | crores | 0 of 9 | 5 of 9 | 9 of 9 |
| Swaraj Suiting | 85 | lakhs | 3 of 9 | 5 of 9 | 9 of 9 |
| Infosys | 353 | crores | 0 of 8 | 8 of 8 | 8 of 8 |
| Shree Karni Fabcom (holdout) | 140 | lakhs | 0 of 9 | 5 of 9 | 9 of 9 |

Infosys has no borrowings, so it has eight figures. It began as a holdout and scored 6 of 8 with one invented debt figure; fixing that moved it to "dev". Only Shree Karni was never used for tuning. The LLM was not run with the old cut-off, but in four of the five reports none of the figures appear in the first 15,000 characters. Five reports is a small sample, and LLM results can vary between runs.

### Short made-up documents

Results on 13 made-up documents with hand-written answers. "Fallback" is the offline extractor used when the LLM call fails. The 8 "dev" documents were used while fixing the fallback; the 5 "holdout" ones were written afterwards.

| Extractor | Dev | Holdout |
|---|---|---|
| Fallback, before fixes | 16 of 32 fields | 8 of 17 |
| Fallback, after fixes | 31 of 32 | 15 of 17 |
| LLM, `openai/gpt-oss-20b` | 31 of 32 | 17 of 17 |
| LLM, `openai/gpt-oss-120b` (default) | 32 of 32 | 17 of 17 |

The 120B figures were measured before one last line was added to the prompt; the free daily limit ran out before a re-run. Both LLMs also filled in one net profit that the document did not state, by calculating it from the profit margin. This is a small, clean test set. No scanned documents have been tested.

## Project Structure

```
├── backend/
│   ├── app/
│   │   ├── api/
│   │   │   ├── routes.py          # FastAPI endpoints (auth-protected)
│   │   │   └── auth_routes.py     # Registration, login, approval & account management
│   │   ├── core/
│   │   │   ├── config.py          # Settings & environment
│   │   │   ├── database.py        # PostgreSQL connection
│   │   │   └── security.py        # Password hashing & JWT auth
│   │   ├── models/models.py       # SQLAlchemy ORM models
│   │   ├── schemas/schemas.py     # Pydantic schemas
│   │   ├── services/
│   │   │   ├── document_service.py    # PDF parsing + OCR
│   │   │   ├── extraction_service.py  # LLM financial extraction
│   │   │   ├── statement_pages.py     # Finds the statements in long PDFs
│   │   │   ├── units.py               # Converts every amount to ₹ lakhs
│   │   │   ├── validation_service.py  # Financial validation
│   │   │   ├── research_service.py    # Web intelligence
│   │   │   ├── promoter_service.py    # Promoter risk analysis
│   │   │   ├── risk_scoring_service.py # ML + SHAP
│   │   │   └── cam_report_service.py  # CAM report generation
│   │   └── ml/
│   │       ├── generate_data.py       # Synthetic training data
│   │       └── train_model.py         # Model training
│   ├── main.py                    # FastAPI app entry point
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── App.jsx
│   │   ├── components/Layout.jsx
│   │   ├── pages/
│   │   │   ├── HomePage.jsx       # Company listing
│   │   │   ├── CompanyPage.jsx    # New company form
│   │   │   └── DashboardPage.jsx  # Analysis dashboard
│   │   ├── services/api.js        # API client
│   │   └── styles/index.css
│   ├── package.json
│   └── Dockerfile
└── docker-compose.yml
```
