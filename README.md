# ExPi

**ExPi** is an AI/ML research workflow agent for planning, running, auditing and explaining reproducible tabular machine-learning experiments.

## Version 1 scope

- CSV datasets only.
- Tabular classification and regression.
- Dataset profiling and quality checks.
- Protocol-aware experiment plans and leakage warnings.
- Human approval before model execution.
- A small allow-list of model recipes.
- Run tracking, diagnostics and evidence-linked reports.

## Architecture

- `frontend/`: React + TypeScript + Vite client (Mahi).
- `backend/app/api/`, `schemas/`, `db/`, `models/`, `repositories/`, `jobs/`: FastAPI application and persistence (Mahi).
- `backend/app/contracts/`: shared internal data contracts (Faizan + Mahi; changes require agreement).
- `backend/app/services/`: dataset, protocol, ML, agent, tracking and reporting services (Faizan).
- `backend/app/worker/`: execution lifecycle integration (shared; agree before changing).
- `docs/`: source of truth for architecture, API routes, contracts, ownership and workflow.

## Before coding

1. Read `docs/ARCHITECTURE.md`.
2. Read `docs/API_CONTRACT.md` and `docs/INTEGRATION_CONTRACT.md`.
3. Read `docs/OWNERSHIP.md` and `docs/DEVELOPMENT_WORKFLOW.md`.
4. Do not rename routes, fields, statuses, model IDs, folders or public service functions without a joint change.
5. Create feature branches from the same up-to-date `main` branch.

## Local setup

The initial repository contains the agreed structure and contracts. The frontend and backend dependencies and executable app entry points will be initialized in the implementation branches. Follow the setup instructions added to `frontend/README.md` and `backend/README.md` after initialization.

## Data and secrets

- Never commit `.env`, API keys, private datasets, uploaded files, MLflow runs or generated artifacts.
- Only commit sample datasets that are public, licensed for redistribution and small enough for the repository.
- Copy `.env.example` to `.env` locally and put secrets only in `.env`.

## Team

- **Faizan:** AI/ML engine, LangGraph workflow, protocol validation, experiment tracking and ML evaluation.
- **Mahi:** React frontend, FastAPI routes, API schemas, database, persistence and UI/API integration.
- **Both:** shared contracts, integration tests, code review and end-to-end demos.
