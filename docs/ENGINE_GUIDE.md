# ExPi Engine Guide

This guide covers Faizan-owned engine code and the supported boundary consumed by the application layer.

## 1. Engine scope

ExPi v1 is a reproducible research workflow for CSV-based tabular classification and regression. The engine profiles data, validates experiment protocols, executes allow-listed model recipes, tracks runs and produces evidence-linked reports.

The engine does not own HTTP routing, database implementation, application startup, worker scheduling or frontend code.

## 2. Service ownership

| Directory/file | Responsibility |
|---|---|
| `app/services/data/` | CSV loading, validation, dataset profiling and fingerprints |
| `app/services/protocol/` | Split planning, protocol validation and leakage heuristics |
| `app/services/ml/` | Preprocessing pipelines, model registry, training, metrics and diagnostics |
| `app/services/agent/` | LangGraph state, planning and experiment workflow |
| `app/services/tracking/` | Run tracking, metadata and reproducibility information |
| `app/services/reporting/` | Research report generation |
| `app/services/facade.py` | Stable public interface and persistence-aware execution orchestration |
| `app/contracts/` | Shared domain and persistence contracts; coordinate changes with Mahi |

## 3. Public integration boundary

Application code imports from `app.services.facade`, not from internal ML, agent, tracking or reporting modules.

The eight established facade functions remain available:
- `profile_dataset`
- `create_experiment_plan`
- `validate_experiment_plan`
- `approve_and_execute_experiment`
- `reject_experiment`
- `get_experiment_snapshot`
- `get_experiment_runs`
- `generate_experiment_report`

The persistence-aware lifecycle functions are:
- `configure_persistence`
- `configure_execution_lease`
- `execute_claimed_experiment`
- `renew_execution_lease`
- `retry_experiment`
- `recover_expired_executions`

Their exact signatures and adapter requirements are maintained in [INTEGRATION_CONTRACT.md](INTEGRATION_CONTRACT.md).

## 4. Persistence and execution guarantees

When a persistence adapter is configured:

- The adapter is the durable source of experiment and run state.
- Approval atomically enqueues an execution attempt; API requests do not perform model training.
- A worker claims an attempt and supplies its experiment ID, execution ID and worker ID to the facade.
- The facade reconstructs the approved prepared experiment from persisted data; it does not call the planner again.
- The dataset SHA-256 fingerprint is checked before execution.
- Each completed model run is persisted immediately.
- Lease renewal and run persistence are serialized for an active execution to avoid stale version races.
- Execution stops between candidate models when ownership is lost; an already-running model may need to finish before the stop is observed.
- Partial run records are retained if later execution fails or the attempt is interrupted.
- An experiment is completed if at least one run completes successfully; otherwise it is failed.
- Retry creates a new execution ID and preserves prior attempts and runs.
- Expired attempts can be marked interrupted without deleting partial results.

The application owns the concrete adapter, database transactions, worker loop, heartbeat schedule and recovery schedule. See [INTEGRATION_CONTRACT.md](INTEGRATION_CONTRACT.md).

## 5. Local development and tests

Run commands from `backend/`:

```powershell
python -m unittest discover -s tests/unit -p "test_*.py" -v
python -m unittest tests.unit.test_persistence_aware_facade -v
```

The full engine unit suite passed **128 tests** on the `feat/faizan-engine-foundation` branch at the time this guide was written.

The persistence-aware facade tests use a fake in-memory adapter. They verify facade lifecycle behavior and protocol interactions; they do not replace integration tests against Mahi's concrete SQLite adapter.

## 6. Change and Git rules

- Keep engine implementation changes within Faizan-owned service directories and engine unit tests.
- Do not modify Mahi-owned API, schema, database, model, repository, worker or frontend files.
- Do not change `app/contracts/persistence.py` unilaterally; coordinate contract changes with Mahi.
- Preserve established public facade signatures unless both owners approve a migration.
- Add or update tests for engine behavior changes.
- Run the complete unit suite before pushing engine changes.
- Keep the feature branch focused and coordinate integration/merge timing with Mahi.

## 7. Known integration note

The current persistence protocol cannot durably store the rejection reason passed to `reject_experiment()`. This limitation is recorded in [INTEGRATION_CONTRACT.md](INTEGRATION_CONTRACT.md) and needs a joint application/contract decision if durable rejection reasons are required.
