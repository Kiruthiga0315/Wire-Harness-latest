# Baseline test results

Executed 2 December 2026 on macOS arm64 with Python 3.11.9, Node 24.13.0 and npm 11.6.2. Dependency installations, tests and the build ran in a temporary copy so startup seeding, logs, caches and generated bundles never touched the supplied workspace.

| Command or check | Outcome |
|---|---|
| `git status --short`, `git rev-parse HEAD` | Both failed because the directory has no Git metadata. Baseline commit SHA, incoming tracked changes and Git untracked status are unavailable. The pre-work SHA-256 snapshot provides the local comparison. |
| `python3 -m pip install --dry-run --disable-pip-version-check --retries 0 -r requirements-dev.txt -r backend/requirements-dev.txt` | First sandboxed attempt failed to resolve the declared headless OpenCV distribution. |
| `python3 -m venv .phase00-venv`; `.phase00-venv/bin/python -m pip install --disable-pip-version-check --retries 0 -r requirements-dev.txt -r backend/requirements-dev.txt` | Network-approved retry installed successfully. Key resolved versions: FastAPI 0.165.0, SQLAlchemy 2.1.9, OpenCV headless 4.14.0.94, scikit-image 0.26.0, Streamlit 1.68.0, pytest 8.4.2. |
| `.phase00-venv/bin/python -m pip check` | PASS, no broken requirements. Host warned about its unwritable pip cache. |
| `PYTHONDONTWRITEBYTECODE=1 python3 -m pytest -q -p no:cacheprovider tests` (once from root and once from backend, ambient Python) | 14 + 21 passed. Ambient pytest-asyncio warned about unspecified default fixture loop scope. |
| `PYTHONDONTWRITEBYTECODE=1 .phase00-venv/bin/python -m pytest -q -p no:cacheprovider tests` (root) | 14 passed, 0 failed, 34.63 s. Covers upload validation and exports, engineering evidence, adapter disabled behavior, repeatability and Streamlit startup/styles. |
| `cd backend` and `PYTHONDONTWRITEBYTECODE=1 ../.phase00-venv/bin/python -m pytest -q -p no:cacheprovider tests` | 21 passed, 0 failed, 32.82 s. Covers health/JPEG, checkpoints, colour, segmentation, graph, mock evaluator and report formats. |
| `cd frontend` and `npm ci --cache "$scratch/npm-cache" --fetch-retries=0` | First sandboxed attempt emitted npm's exit-handler error. Network-approved retry succeeded, adding 31 packages. npm reported 4 audit findings (1 moderate and 3 high), with no dependency changes applied. |
| `cd frontend` and `npm run build` | Bundled installer tree failed with `tsc: Permission denied`. After native npm install, TypeScript and Vite 8.2.1 build passed. Rebuilt JS and CSS matched the bundled asset hashes. |
| `cd frontend` and `npm run lint` | Script failed in both dependency trees with `eslint: command not found`. ESLint is absent from the declared dependencies. Lint assertions **NOT RUN**. |
| `python3 run.py --check` | Supplied workspace failed with PermissionError selecting the bundled Windows `backend/.venv/Scripts/python.exe`. Temporary copy excluding that environment passed with its native Python and clean npm install. |
| `docker compose config --quiet` | PASS, Compose config parsed. PostgreSQL integration and real deployment **NOT RUN**. |
| React test suite, browser end-to-end tests, real camera, calibration, production inspection validation | **NOT RUN**. No declared React test script or browser suite. No approved physical validation setup or labels supplied. |

The first clean-environment pytest invocation raced installation and returned `No module named pytest`. Both suites were rerun after installation finished, yielding the pass counts above. These tests demonstrate fixture and synthetic behavior, including explicit mock expectations. They establish no factory accuracy or measurement tolerances.

## Existing functional limitations

- Live Inspection previews a selected image but sends only a model ID to the mock endpoint. The reports page pairs mock checkpoint values with real uncalibrated graph measurements.
- The cloud upload path returns engineering evidence and overall NOT_EVALUATED. Color runs on the packaged image in its separate engineering route.
- The supplied runtime bundle requires a clean native environment on macOS. Lint remains unavailable after installing the lockfile.
- Snapshot change accounting is in the [phase report](../implementation/PHASE_00_REPORT.md).
