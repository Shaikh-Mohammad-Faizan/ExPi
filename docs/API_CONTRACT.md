# ExPi HTTP API Contract — v1

**This file is the source of truth for route paths, methods, JSON names and status values.** All JSON fields use `snake_case`. Route changes require agreement from Faizan and Mahi and must update this document, FastAPI schemas, frontend types and tests together.

Base prefix: `/api/v1`

## 1. Health

`GET /api/v1/health`

Response:

```json
{ "status": "ok", "service": "expi-api" }
```

## 2. Upload a dataset

`POST /api/v1/datasets`

Content type: `multipart/form-data`; field name: `file` (CSV only).

Response example:

```json
{
  "dataset_id": "ds_001",
  "filename": "customer_churn.csv",
  "status": "uploaded"
}
```

Dataset status values: `uploaded`, `profiling`, `ready`, `failed`.

## 3. Get dataset profile

`GET /api/v1/datasets/{dataset_id}/profile`

Response shape:

```json
{
  "dataset_id": "ds_001",
  "filename": "customer_churn.csv",
  "row_count": 1000,
  "column_count": 8,
  "duplicate_row_count": 0,
  "columns": [
    {
      "name": "age",
      "data_type": "integer",
      "missing_count": 0,
      "unique_count": 54
    }
  ],
  "warnings": []
}
```

Column list above is illustrative; real responses include one entry per column.

## 4. Create an experiment

`POST /api/v1/experiments`

Request:

```json
{
  "dataset_id": "ds_001",
  "target_column": "churn",
  "task_type": "classification",
  "research_question": "Compare baseline and tree-based models for churn classification.",
  "candidate_models": ["dummy_baseline", "random_forest", "hist_gradient_boosting"]
}
```

Task types: `classification`, `regression`.

Initial model IDs: `dummy_baseline`, `random_forest`, `hist_gradient_boosting`. Add a model ID only by agreement and only after implementation and tests exist. XGBoost is not required in the initial scaffold.

Response example:

```json
{
  "experiment_id": "exp_001",
  "status": "awaiting_approval",
  "plan": {},
  "warnings": []
}
```

`plan` is an `ExperimentPlan` object as defined in `INTEGRATION_CONTRACT.md`.

## 5. Get experiment state

`GET /api/v1/experiments/{experiment_id}`

Response includes: `experiment_id`, `status`, `stage`, `plan`, `warnings`, `created_at`, `updated_at`.

Experiment status values: `planning`, `awaiting_approval`, `queued`, `running`, `completed`, `failed`, `rejected`.

## 6. Approve an experiment

`POST /api/v1/experiments/{experiment_id}/approve`

Request:

```json
{ "approved": true }
```

Response:

```json
{ "experiment_id": "exp_001", "status": "queued" }
```

Only an experiment in `awaiting_approval` may be approved.

## 7. Reject an experiment

`POST /api/v1/experiments/{experiment_id}/reject`

Request:

```json
{ "reason": "Please use a group-aware split for this dataset." }
```

Response:

```json
{ "experiment_id": "exp_001", "status": "rejected" }
```

## 8. List experiment runs

`GET /api/v1/experiments/{experiment_id}/runs`

Response:

```json
{
  "experiment_id": "exp_001",
  "runs": [
    {
      "run_id": "run_001",
      "model_id": "random_forest",
      "status": "completed",
      "metrics": { "macro_f1": 0.74 },
      "parameters": { "n_estimators": 200 },
      "started_at": "2026-12-15T10:00:00Z",
      "finished_at": "2026-12-15T10:00:12Z"
    }
  ]
}
```

Run status values: `queued`, `running`, `completed`, `failed`.

## 9. Get final report

`GET /api/v1/experiments/{experiment_id}/report`

Returns a structured `ExperimentReport` object. It must separate measured metrics, heuristic warnings, limitations and LLM-generated interpretation.

## Global conventions

- IDs are strings and are treated as opaque by the frontend.
- Timestamps are ISO 8601 UTC strings.
- Errors use FastAPI's standard error response initially; a common error schema may be introduced by joint agreement.
- Use `snake_case` in JSON. Frontend display labels may use title case, but transmitted keys must not change.
- Do not add polling, WebSocket or streaming routes until both owners agree on the interface.
