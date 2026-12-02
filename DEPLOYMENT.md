# Full-stack startup and configuration

Use the installation commands in [README.md](README.md). The supported application stack is the React build and the FastAPI service. Native developer startup uses Vite and Uvicorn. The repository supplies no public hosting configuration for either service.

## Configuration

- Backend reads the repository root `.env`. Copy `.env.example` if overriding defaults. `DATABASE_URL` defaults to the local SQLite database. `FRONTEND_URL` is a comma-separated allowlist of browser origins for CORS.
- Export `VITE_API_BASE_URL` before running Vite or building the frontend, or use `frontend/.env.local`. The default is `http://127.0.0.1:8000`. Build-time changes require rebuilding the browser bundle.
- The standard local launcher uses ports 8000 and 5173. For another API bind address or port, start Uvicorn directly with matching flags and point Vite at the actual browser-reachable API URL.
- `MODEL_WEIGHTS_PATH` only discovers a candidate weight file. Inference requires a validated loader and class/rule adapter. The model status always describes availability explicitly.
- The sample-dependent local Engineering widgets use an authorized fixture in `data/test_images`. Inspection uploads are independent of that sample and of database availability.

## Database and build

SQLite schema creation happens on API startup. For an optional local PostgreSQL instance, run `docker compose --profile production-db up -d postgres` and set the backend `DATABASE_URL` to your PostgreSQL DSN before startup. Compose's bundled password is a local example only.

Run `npm --prefix frontend run build` to generate `frontend/dist`. Serve the output from an approved static host with SPA navigation fallback and configure its exact origin in `FRONTEND_URL`. Build output is reproducible from the frontend source and lockfile. The FastAPI API is a separate process and does not serve this bundle.

## Evidence handling

The upload endpoint returns a request-scoped result without storing source images or reports in a database. The current browser tab retains one completed result for display and export. Choose an approved location for downloaded factory evidence.
