# ExPi Development Workflow

## Initial repository setup

1. Faizan creates the GitHub repository and pushes this scaffold to `main`.
2. Mahi clones the same repository after the initial commit is pushed.
3. Both read the docs and confirm the folder ownership and contracts.
4. Only then do both create their own feature branches from the latest `main`.

## Branch naming

Examples:

- `feat/faizan-data-profiler`
- `feat/faizan-protocol-validator`
- `feat/faizan-agent-workflow`
- `feat/mahi-react-shell`
- `feat/mahi-fastapi-datasets`
- `feat/mahi-database`

## Daily sync

- Before starting: pull the latest `main` and check whether shared contracts changed.
- During work: commit small changes on your own branch.
- Before integration: run your module's tests and open a pull request.
- After merge: both pull the updated `main` before continuing.

## Integration cadence

Integrate at least twice each week; aim for a working end-to-end demo every week.

1. First vertical slice: React CSV upload → FastAPI → Faizan profiler → JSON profile → React profile screen.
2. Second slice: create experiment → LangGraph plan → protocol validation → approval screen.
3. Third slice: approve → model execution → MLflow/run records → run comparison UI.
4. Fourth slice: diagnostics → report generation → report UI.

Do not wait until the end to connect modules. Use mock data only when it matches the contract exactly, then replace it with the real service.

## Pull request checklist

- [ ] Scope is limited and owner is clear.
- [ ] No undocumented route, field, status, model ID or public function rename.
- [ ] Tests added/updated and passing.
- [ ] No secrets, private data or generated artifacts committed.
- [ ] Docs updated if a shared contract or setup changed.
- [ ] The other owner reviewed changes that affect integration.
