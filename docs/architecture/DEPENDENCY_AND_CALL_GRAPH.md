# Dependency and call graph

## Entry points

- Local station: `run.cmd` → `run.py` → Uvicorn `app.main:app` and npm/Vite. Backend: Python, FastAPI, Starlette, Pydantic, SQLAlchemy, SQLite by default, psycopg for PostgreSQL. Browser: TypeScript, React, React Router, Lucide, CSS, Vite.
- Cloud upload: `run_streamlit.cmd` or `streamlit run streamlit_app.py` → `main` → `decode_uploaded_image` → cached `InspectionEngine.inspect_harness` → result tables and PNG/JSON/CSV downloads. This path uses OpenCV, NumPy, scikit-image and Pillow and does not depend on the API database.
- `InspectionEngine.inspect_harness` → `HarnessSegmentationService.segment` → `HarnessGraphService.analyse` → measurement conversion, engineering rule status, annotation → `InspectionResult.to_summary_dict`.
- FastAPI `lifespan` → database probe → schema creation + seed. Route handlers → `get_db` → SQLAlchemy session → `ProductModel` and `Checkpoint`. The settings module loads root `.env`, resolves project-relative paths, and caches `Settings`. Logging goes to `logs`. Frontend Vite settings and `VITE_API_BASE_URL` configure the browser; component state holds transient data and Streamlit session state holds the per-upload result. Reports are generated on demand.
- Root requirements describe Streamlit, backend requirements describe FastAPI, and the frontend package lock describes the browser toolchain. `docker-compose.yml` supplies PostgreSQL development infrastructure. `DEPLOYMENT.md` describes Streamlit deployment, and `.streamlit/config.toml` configures it. Existing Windows launchers and the shortcut are part of the baseline.

## React pages

All routes use `frontend/src/layouts/AppShell.tsx`. Page files are under `frontend/src/pages`.

| Route | Page and current workflow |
|---|---|
| `/` | `DashboardPage`, mock metrics and trend |
| `/live` | `LiveInspectionPage`, demo fetch/local upload preview, `HarnessBoard`, checkpoint selection and mock evaluation |
| `/engineering` | `EngineeringViewPage`, segmentation, graph, `EngineeringCheckpointEditor` CRUD and `ColorInspectionPanel` |
| `/models` | `ModelsPage`, static demo recipe |
| `/cameras` | `CamerasPage`, mock camera cards |
| `/reports` | `ReportsPage`, report load, filter, annotated preview and CSV download |
| `/checkpoints`, `/measurements`, `/calibration`, `/history`, `/settings` | `ComingSoonPage` with tailored copy |
| `*` | `ComingSoonPage`, page not found |

## FastAPI routes

Application routes are registered by `backend/app/api/router.py`; handlers live in `backend/app/api/routes`.

| Method and path | Handler and downstream calls |
|---|---|
| GET `/` | `main.root` service metadata |
| GET `/docs`, `/docs/oauth2-redirect`, `/redoc`, `/openapi.json` | FastAPI-generated documentation and schema |
| GET `/api/health` | `health.health_check` → DB probe; shell polls via `useSystemHealth` |
| GET `/api/test-images/harness_sample_01.jpeg` | `images.get_demo_image` → `resolve_demo_image` → file response |
| POST `/api/engineering/segmentation/demo` | `engineering.segment_demo_image` → demo asset → segmentation → PNG data URLs |
| POST `/api/engineering/harness-graph/demo` | `engineering.analyse_demo_harness_graph` → segmentation → graph → evidence DTO and PNG data URLs |
| POST `/api/engineering/color-inspection` | `engineering.inspect_checkpoint_colour` → scoped checkpoint + demo asset → ROI colour evidence |
| GET/POST `/api/models/{model_id}/checkpoints` | `checkpoints.list_checkpoints` / `create_checkpoint` → `CheckpointService` |
| PUT/DELETE `/api/models/{model_id}/checkpoints/{checkpoint_id}` | `checkpoints.update_checkpoint` / `delete_checkpoint` → `CheckpointService` |
| POST `/api/inspections/demo/process` | `inspections.process_demo_inspection` → enabled CP recipe → `MockInspectionService.evaluate` |
| GET `/api/reports/demo` | `reports.get_demo_report` → `_generate_demo_report` → `ReportingService.generate` → JSON and annotation |
| GET `/api/reports/demo/export.csv` | `reports.export_demo_report_csv` → same generator → CSV |

Browser API methods are in `frontend/src/services/api.ts`. Vite's SPA fallback serves React routes. The upload-driven Streamlit path does not invoke the mock evaluator.
