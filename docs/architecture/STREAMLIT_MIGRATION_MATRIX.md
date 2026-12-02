# Streamlit migration matrix

A = presentation, B = interaction/state, C = independent logic, D = existing shared implementation, E = unique workflow, F = uncertain until verified. All Streamlit UI helpers were called by `main` or `_render_result`; their only third-party UI dependency was Streamlit.

| Original file and functions | Class | Contract and unique behavior | Destination | Regression and deletion condition |
|---|---|---|---|---|
| `streamlit_app.py:load_inspection_engine` | B, D | No arguments → cached engine with project-relative weight discovery | FastAPI engine creation per request; read-only model metadata API | Model availability assertions; remove after upload verification |
| `streamlit_app.py:_inject_style` | A | Injects standalone responsive UI styles | Existing React layout and responsive CSS | Responsive browser checks; safe after shell verification |
| `streamlit_app.py:_result_table_rows`, `_measurement_rows` | A, E | Result → rule status/expected/actual/reason and measurements with units/method | Live summary and Reports rule/measurement views | Structured API and browser checks |
| `streamlit_app.py:_branch_rows`, `_junction_rows` | A, E | Result → branch path/chord/orientation and junction position/incident angles | Reports evidence sections and live evidence | Existing graph + API assertions |
| `streamlit_app.py:_terminal_distance_rows`, `_branch_pair_rows` | A, E | Result → nearest endpoint and branch-pair evidence | Reports evidence sections and live evidence | Real-image output equivalence |
| `streamlit_app.py:_render_result` | A, E | Result and original BGR → source/annotated views, objects, warnings and exports | Live image viewer and Reports, PNG/JSON/CSV | Upload/export consistency and browser checks |
| `streamlit_app.py:main` | B, E | Upload bytes, variant and engineering sliders → preview, explicit run, isolated result and errors | Live controls, multipart endpoint, browser-session report state | Invalid uploads, actual upload and failure handling |
| `backend/app/services/cloud_io.py` | C, D | Validate/decode bounded JPEG/PNG, PNG encoding, JSON/CSV serialization | Keep original functions; FastAPI calls them | Original cloud I/O tests retained |
| `backend/app/services/inspection_engine.py` and three CV services | C, D | Independent OpenCV/NumPy/scikit-image inspection, colour and graph logic | Canonical FastAPI pipeline | Original engineering tests and image comparisons |
| `tests/test_streamlit_startup.py` | A, B | Two assertions for startup/upload affordance and responsive styling | Stack startup and upload-control/responsive checks | Migrate before deleting framework dependency |
| `run_streamlit.cmd`, `.streamlit/config.toml`, root runtime manifest and active README/deployment instructions | A, B | Standalone launch, runtime settings, dependencies and documentation | FastAPI/React launcher and canonical manifests | Clean install/startup without framework |
| Historical cloud audit and Phase 00 docs | D | Historical evidence and recovery context | Preserve in place | No deletion |


The workflow destinations were implemented before removing the four standalone runtime/test files. The 35-test baseline was reproduced first. All former engine/upload tests and original mock/report characterization assertions remain. The two framework-specific tests were translated to the FastAPI upload schema, protected source checks, and live/responsive browser verification. All engineering rows above are migrated or retained. The legacy demo report API and its mock-format payload are deliberately inaccessible from the active API.
