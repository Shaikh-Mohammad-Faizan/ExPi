# Backend

Mahi owns FastAPI routing, persistence and application lifecycle. Faizan owns the experiment engine under `app/services/`. Both must follow `../docs/API_CONTRACT.md` and `../docs/INTEGRATION_CONTRACT.md`. API route handlers call only `app.services.facade` for engine functionality.
