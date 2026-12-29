# ExPi

**ExPi** is an AI/ML research workflow application for planning, running, tracking, and reviewing reproducible machine-learning experiments on tabular datasets.

ExPi helps researchers move from a CSV dataset and research question to a validated experiment plan. Experiments require human approval before execution. The backend then runs supported model recipes, records execution progress and run results, and makes structured reports available for review.

The current implementation focuses on CSV-based tabular **classification** and **regression** workflows.

## Technology stack

| Layer | Technologies |
| --- | --- |
| Frontend | React, TypeScript, Vite, React Router, TanStack Query |
| Backend | Python 3.14, FastAPI, Pydantic |
| Persistence | SQLite, SQLAlchemy |
| Data and ML | pandas, NumPy, scikit-learn |

## Main features

- **Dataset Management:** Upload CSV datasets, view stored datasets, inspect dataset profiles, and delete stored datasets.
- **Experiments:** Create experiments by selecting a dataset, target column, task type, research question, and supported candidate models. Review the generated plan and approve or reject it. Failed experiments can be retried.
- **Execution Tracking:** Follow experiment status and execution progress while the backend worker processes approved experiments.
- **Runs:** Review recorded model runs, their statuses, timestamps, parameters, and measured metrics.
- **Reports:** Retrieve structured experiment reports containing summaries, measured results, interpretation, warnings, limitations, and next-experiment hypotheses.

Only supported model recipes are available to experiment execution; ExPi does not execute arbitrary code supplied in a research prompt.

## Project structure

```text
ExPi/
├── frontend/
│   ├── src/
│   │   ├── app/                 # Application layout
│   │   ├── features/
│   │   │   ├── datasets/        # Dataset management UI
│   │   │   ├── experiments/     # Experiment creation and tracking UI
│   │   │   ├── runs/             # Model run history
│   │   │   ├── reports/          # Experiment reports
│   │   │   └── ...               # Overview, settings and supporting pages
│   │   ├── lib/                  # Shared API client and utilities
│   │   └── styles/               # Application styles and theme
│   ├── package.json
│   └── vite.config.ts
├── backend/
│   ├── app/
│   │   ├── api/v1/endpoints/     # FastAPI endpoint modules
│   │   ├── contracts/            # Shared engine and application contracts
│   │   ├── core/                 # Application configuration
│   │   ├── db/                   # Database setup and sessions
│   │   ├── models/               # SQLAlchemy database models
│   │   ├── repositories/         # Persistence operations
│   │   ├── schemas/              # API request and response schemas
│   │   ├── services/             # Dataset and experiment engine services
│   │   └── worker/               # Background experiment execution worker
│   └── pyproject.toml
├── docs/                         # Architecture and API/integration contracts
└── README.md
```

## Prerequisites

- Node.js and npm
- Python **3.14** (the backend project currently requires Python 3.14)
- Git

## Local installation and setup

Clone the repository and move into the project directory:

```bash
git clone https://github.com/Shaikh-Mohammad-Faizan/ExPi.git
cd ExPi
```

### 1. Set up the frontend

Open a terminal in the project root and run:

```bash
cd frontend
npm install
```

### 2. Set up the backend

Open a second terminal in the project root.

**Windows PowerShell:**

```powershell
cd backend
py -3.14 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -e .
```

**macOS / Linux:**

```bash
cd backend
python3.14 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -e .
```

## Run ExPi locally

Keep the frontend and backend running in separate terminals.

**Terminal 1 — Frontend:**

```bash
cd frontend
npm run dev
```

**Terminal 2 — Backend:**

Activate the backend virtual environment if it is not already active, then run:

```bash
cd backend
uvicorn app.main:app --reload
```

Once both servers have started, open:

- **Frontend:** http://localhost:5173
- **Backend API documentation:** http://localhost:8000/docs
- **Backend health endpoint:** http://localhost:8000/api/v1/health

## Local data and configuration

The backend uses SQLite by default with the database URL `sqlite:///./expi.db`. When the backend is started from the `backend/` directory, the database file is created there. Uploaded CSV files are stored under `data/uploads/` in the project root.

The backend also supports configuration through environment variables, including `DATABASE_URL` and `FRONTEND_ORIGIN`. The default frontend origin is `http://localhost:5173`.

Do not commit local database files, uploaded/private datasets, environment files, API keys, or generated artifacts.

## API overview

The FastAPI routes are versioned under `/api/v1`. The main endpoints cover:

- Dataset upload, listing, profiling, and deletion
- Experiment creation, listing, approval, rejection, retry, and progress
- Experiment run retrieval and report retrieval
- Workspace settings and health checks

For detailed request and response contracts, see the documentation in the `docs/` directory.

## Development notes

- The current workflow supports CSV tabular classification and regression.
- Human approval is required before an experiment is queued for execution.
- Model execution is handled by the backend worker.
- The frontend communicates with the backend API; it does not run model training itself.
- Keep API routes and shared contracts consistent with the documentation when contributing.
