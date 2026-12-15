# ExPi Ownership Matrix

| Area | Owner | Rules |
|---|---|---|
| `frontend/` | Mahi | React + TypeScript UI, pages, components, client API calls and UI tests. |
| `backend/app/api/` | Mahi | FastAPI routes and router composition. Routes must follow `API_CONTRACT.md`. |
| `backend/app/schemas/` | Mahi | HTTP request/response schemas; map to shared contracts. |
| `backend/app/db/`, `models/`, `repositories/`, `jobs/`, `core/`, `main.py` | Mahi | Persistence, configuration, API startup and application/job lifecycle. |
| `backend/app/services/data/` | Faizan | CSV loading, validation, fingerprinting and profiling. |
| `backend/app/services/protocol/` | Faizan | Split planning, protocol validation and leakage heuristics. |
| `backend/app/services/ml/` | Faizan | Pipelines, model registry, training, metrics and diagnostics. |
| `backend/app/services/agent/` | Faizan | LangGraph state, nodes, prompts and workflow logic. |
| `backend/app/services/tracking/` | Faizan | MLflow integration and reproducibility manifest. |
| `backend/app/services/reporting/` | Faizan | Evidence-linked report generation. |
| `backend/app/services/facade.py` | Faizan | Stable public functions consumed by Mahi's API routes. |
| `backend/app/contracts/` | Both | Shared Pydantic domain contracts; change only by agreement. |
| `backend/app/worker/` | Both | Execution lifecycle boundary; agree before changing. |
| `docs/`, root files | Both | Keep documentation and setup instructions accurate. |
| `tests/` | Each owner for own modules; both for end-to-end | Every feature adds/updates tests. |

## Non-negotiable ownership boundaries

1. Faizan does not create or rename FastAPI routes.
2. Mahi does not implement ML algorithms or LangGraph nodes.
3. Mahi calls only `services/facade.py`, not deep engine internals.
4. Neither owner changes shared contracts unilaterally.
5. Both owners integrate and test a complete vertical slice each week.
