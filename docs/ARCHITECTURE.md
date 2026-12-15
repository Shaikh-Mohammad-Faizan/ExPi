# ExPi Architecture

## Product boundary for v1

ExPi is a research workflow agent, not an unrestricted code-generation agent. Version 1 supports CSV-based tabular classification and regression. The system profiles data, proposes a validated experimental protocol, waits for human approval, executes only allow-listed model recipes, records provenance and generates an evidence-linked report.

## Runtime flow

1. React + TypeScript collects the CSV, target, task type and research question.
2. FastAPI validates requests, stores dataset/experiment metadata and exposes status/results.
3. The LangGraph workflow coordinates profile → plan → protocol validation → human approval → execution → analysis → report.
4. Deterministic Python services perform CSV parsing, checks, splitting, preprocessing, model training and metrics.
5. MLflow tracks runs and artifacts; the application database stores projects, datasets, experiment state, approvals and job state.
6. React polls/requests status and displays the profile, plan, runs, diagnostics and report.

## Layer responsibilities

- Frontend: presentation, client-side form validation and API calls only. No model training, secrets or direct MLflow access.
- API: HTTP contract, authorization boundary if added, request validation, persistence and service orchestration.
- Contracts: shared typed inputs/outputs between API and engine. Changes require agreement from both owners.
- Services: domain logic and agent/ML work. The LLM may propose and explain; deterministic tools validate, execute and record evidence.
- Worker: bounded model execution. No arbitrary shell or generated Python execution.

## Research-integrity requirements

- Preprocessing must be fitted inside training folds/pipelines.
- Split selection must reflect data structure (stratified, group-aware or time-aware when required).
- The holdout test set must not be repeatedly used for model selection.
- Every run records dataset fingerprint, split strategy/seed, model parameters, code version, package versions and metrics.
- The report distinguishes measured results, heuristic warnings and LLM-generated interpretation.

## Deliberately deferred

Multi-user auth, remote deployment, arbitrary user code execution, image/audio datasets, multi-agent swarms, Optuna search, distributed queues and broad model catalogues are not part of the first vertical slice.
