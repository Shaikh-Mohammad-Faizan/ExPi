# Contributing to ExPi

## Branch rules

- `main` must remain runnable and reviewed.
- Work only on a feature branch; do not commit directly to `main`.
- Suggested names: `feat/faizan-data-profiler`, `feat/faizan-agent-workflow`, `feat/mahi-react-shell`, `feat/mahi-fastapi`.
- Open a pull request for every merge into `main`.

## Contract rules

- `docs/API_CONTRACT.md` is the source of truth for HTTP routes and JSON field names.
- `docs/INTEGRATION_CONTRACT.md` is the source of truth for the Python engine interface and shared contract models.
- All JSON uses `snake_case`.
- Do not independently rename endpoints, fields, enum values, model IDs, public functions or directories.
- A shared-contract change requires agreement from both Faizan and Mahi, updates to the docs, backend models, frontend types and tests in the same coordinated change.

## Development rules

- Keep pull requests small and focused.
- Add/update tests with each feature.
- Use mock API responses only when they match the documented contract exactly.
- Integrate continuously: at least twice each week, and demonstrate one complete vertical slice every week.
- Never commit secrets, uploads, private datasets, generated reports or MLflow artifacts.
