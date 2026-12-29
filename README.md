# ExPi — AI/ML Research Experiment Platform

**Explore. Experiment. Explain.**

ExPi is an AI/ML research experiment platform designed to simplify and structure the machine learning experimentation process. It helps users move from raw datasets to machine learning experiments, model evaluation, and research-oriented insights through a unified application.

## Overview

Machine learning research involves several repetitive stages, including dataset preparation, model selection, experimentation, evaluation, and documentation.

ExPi brings these stages together into a single workflow, allowing users to manage datasets, create experiments, execute machine learning models, monitor results, and generate structured reports.

The platform focuses on reproducibility, experiment tracking, transparency, and making machine learning results easier to understand.

## Features

### 1. Dataset Management
- Upload and manage CSV datasets.
- View available datasets.
- Inspect dataset profiles and statistical information.
- Understand dataset structure and characteristics.

### 2. Experiment Creation
- Create machine learning experiments using uploaded datasets.
- Configure classification and regression tasks.
- Select target columns.
- Define research questions.
- Specify candidate machine learning models.

### 3. Experiment Intelligence
- Analyse dataset characteristics.
- Generate structured experiment plans.
- Recommend suitable model approaches.
- Support protocol-aware experimentation.
- Provide human review and approval before execution.

### 4. Experiment Execution
- Execute approved machine learning experiments.
- Track execution status and progress.
- Manage individual experiment runs.
- Handle execution failures and recovery.
- Preserve experiment results and execution information.

### 5. Run Tracking
- View experiment execution history.
- Inspect run statuses and timestamps.
- Review model parameters and evaluation metrics.
- Compare results across different runs.

### 6. Research Reports
- Generate structured experiment reports.
- Review model performance and measured results.
- Understand experiment interpretations.
- Identify warnings and limitations.
- Explore possible research hypotheses and future improvements.

## Technology Stack

| Layer | Technologies |
|---|---|
| Frontend | React, TypeScript, Vite |
| Routing | React Router |
| Data Fetching | TanStack Query |
| Backend | Python, FastAPI |
| Validation | Pydantic |
| Database | SQLite, SQLAlchemy |
| Data Processing | Pandas, NumPy |
| Machine Learning | Scikit-learn |
| Version Control | Git, GitHub |

## Project Structure

```text
ExPi/
│
├── backend/
│   ├── app/
│   │   ├── api/
│   │   │   └── v1/
│   │   ├── contracts/
│   │   ├── core/
│   │   ├── db/
│   │   ├── models/
│   │   ├── repositories/
│   │   ├── schemas/
│   │   ├── services/
│   │   └── worker/
│   │
│   ├── tests/
│   └── pyproject.toml
│
├── frontend/
│   ├── public/
│   ├── src/
│   │   ├── app/
│   │   ├── features/
│   │   ├── lib/
│   │   └── styles/
│   └── package.json
│
├── .gitignore
└── README.md
```

## Getting Started

### Prerequisites

Make sure the following are installed:

- Python 3.14
- Node.js
- npm
- Git

### 1. Clone the Repository

```bash
git clone https://github.com/Shaikh-Mohammad-Faizan/ExPi.git
cd ExPi
```

### 2. Backend Setup

Navigate to the backend directory:

```bash
cd backend
```

Create a virtual environment:

**Windows PowerShell**

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

**macOS / Linux**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Install backend dependencies:

```bash
pip install -e .
```

Start the backend server:

```bash
uvicorn app.main:app --reload
```

Backend URL:

`http://localhost:8000`

Interactive API documentation:

`http://localhost:8000/docs`

### 3. Frontend Setup

Open another terminal and navigate to the frontend directory:

```bash
cd frontend
```

Install dependencies:

```bash
npm install
```

Start the development server:

```bash
npm run dev
```

Frontend URL:

`http://localhost:5173`

## Configuration

The backend supports environment-based configuration.

| Variable | Description |
|---|---|
| `DATABASE_URL` | Database connection URL |
| `FRONTEND_ORIGIN` | Frontend origin used for backend configuration |

The default development database uses SQLite.

Keep environment files, credentials, local databases, and uploaded datasets out of version control.

## API Documentation

ExPi provides backend API endpoints for:

- Dataset management
- Experiment creation and management
- Experiment approval and execution
- Run tracking
- Research report generation

Start the backend and visit:

`http://localhost:8000/docs`

## Architecture

ExPi follows a modular architecture that separates the frontend, backend application layer, persistence layer, and machine learning engine.

The major components include:

- **Frontend:** Provides the user interface for datasets, experiments, runs, and reports.
- **Backend API:** Handles application requests and coordinates workflows.
- **Persistence Layer:** Stores application data and experiment execution state.
- **AI/ML Engine:** Handles experiment preparation, model execution, evaluation, and result generation.
- **Worker:** Manages background experiment execution and progress updates.

## Development and Contribution

Contributions and improvements are welcome.

When working on the project:

1. Follow the existing modular architecture.
2. Maintain compatibility with established interfaces and contracts.
3. Add tests for new functionality.
4. Run relevant tests before submitting changes.
5. Keep credentials and generated files out of commits.

## Project Vision

The vision behind ExPi is to make machine learning experimentation more accessible, systematic, and reproducible.

By combining dataset analysis, experiment intelligence, automated execution, and research reporting, ExPi aims to bridge the gap between machine learning development and structured AI/ML research.

---

**Made by Faizan Shaikh and Mahi Shaik**