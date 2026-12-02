# Phase 00.1 report

**Phase status: COMPLETE for the software baseline.** The owner authorized retirement of the mock endpoints, and the dependency review identified no active known consumers. See the [final sign-off](PHASE_00_1_SIGNOFF.md).

The React/FastAPI stack accepts real upload requests and renders evidence without the retired framework. Reports uses the completed result from the same browser tab. It preserves annotated images, pixel measurements, rule evidence, reporting controls and CSV, JSON, PNG and print/PDF export.

## Acceptance gates

| Gate | Result | Evidence |
|---|---|---|
| A · Framework removal | PASS | Active entry point, launcher, configuration and dependency removed. Clean environment starts both services without the package. |
| B · Functional preservation | PASS with authorized breaking retirement | Engine, independent upload/serialization, graph/colour services and distinct rendering paths retained. Legacy demo API compatibility is limited to HTTP 410 on the station and original test-only adapters. |
| C · UI preservation | PASS for verified workflows | Protected source hashes match; no route or AppShell changes. Existing pages retain their layouts, with controls for engineering evidence. Upload, report, downloads and mobile width verified. |
| D · Real pipeline | PASS | Actual multipart upload, genuine analysis and explicit error when the backend is unavailable. |
| E · Report integrity | PASS | Existing graph and actual result used for both report annotation and export. No stored history claimed. |
| F · Regression | PASS for executed checks | 45 Python tests pass with local image. Clean source-only run 44 pass and 1 private fixture test skips. Browser regression, TypeScript, Vite build, and ESLint passed. |
| G · Reproducibility | PASS for local SQLite stack | Clean dependencies and frontend build, live Uvicorn/Vite startup, optional fixture-independent startup and Compose configuration verified. PostgreSQL service execution unverified. |
| H · GitHub readiness | PASS for reviewed proposed index | Source-only index screened for tokens, credentials, binaries, assets and environments. Local capture inventory excluded. No push or Git initialization in the workspace. |
| I · Factory safety | PASS for status behavior | Unsupported capabilities remain explicit and all tested completed inspections remain NOT_EVALUATED. Physical/factory accuracy has not been established. |

## Scope and limitations

The [migration matrix](../architecture/STREAMLIT_MIGRATION_MATRIX.md) and [consolidation decisions](../architecture/CONSOLIDATION_DECISIONS.md) document the function destinations and compatibility limits. Active legacy demo paths return 410 because they formerly produced mock PASS/NG payloads. Their original logic remains available to characterization tests. Existing Engineering sample APIs continue to use their prior contracts. The Model Library now reads configured non-demo model rows. Only the latest completed result is available in the current tab. There is no server-side report history.

Removed `streamlit_app.py`, `run_streamlit.cmd`, `.streamlit/config.toml`, and `tests/test_streamlit_startup.py`. The root requirements now forward to the backend manifests. Pillow remains a shared decoder dependency. Multipart support is explicit. Reports now produces one export package from the completed graph and summary.

Phase 01 can be planned with owner authorization. Before production use, factory quality must confirm approved recipes and reference images, source/specimen identity, controlled capture, physical calibration, tolerance and review rules, terminal/sticker detection and a validation set. Windows execution, PostgreSQL runtime, and the native operating-system print dialog remain unverified. Browser print invocation and headless PDF rendering were checked. Phase 01 has not started.
