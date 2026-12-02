# Wire-Harness Latest

The station uses React, TypeScript and Vite with a FastAPI backend. Live Inspection accepts JPEG/PNG images, runs the implemented OpenCV segmentation and graph analysis, and exposes candidate coordinates and uncalibrated pixel measurements. Reports displays the latest completed result in the browser tab. It supports CSV, JSON, annotated PNG and print/PDF.

## Install and run

Install Python 3.11+ and Node 20.19+, 22.13+, or 24+ in the supported release lines. Verification used Python 3.11.9 and Node 24.13.0. Use a native virtual environment if an old download includes a Windows environment.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
npm --prefix frontend ci
python run.py --check
python run.py
```

On Windows, use `py -3 -m venv .venv`, activate `.venv\Scripts\Activate.ps1`, and run `python run.py`. The existing `run.cmd` also works with a supported active interpreter or native backend environment.

To start separately, run each command from the repository root in its own terminal.

```sh
python -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000
npm --prefix frontend run dev
```

Open the station at `http://127.0.0.1:5173` and FastAPI documentation at `http://127.0.0.1:8000/docs`. Settings are in [DEPLOYMENT.md](DEPLOYMENT.md). SQLite is the default and requires no external service.

## Inspection and reporting

1. Open Live Inspection and select a JPEG/PNG. The engineering settings allow segmentation and graph tuning and optional colour verification in a specified image ROI.
2. Start inspection. The API validates the upload, executes the existing engine, and returns annotated evidence, graph candidates, calibration status and rule status. The image is processed without modifying the original.
3. Open Reports to inspect and export the same result. Reports holds one completed result in the current browser tab. Reloading clears it, and no historical results are implied.

The engineering result remains NOT_EVALUATED while factory rules, reference matching, physical calibration and a validated detector are unavailable. ROI colour checks are engineering evidence. Lengths are in pixels. The included Dashboard and Camera development pages retain their existing mock behavior.

The optional local image under `data/test_images` supports the existing Engineering panels and the “Load demo image” control. Supply an authorized `harness_sample_01.jpeg` or legacy `harness_sample_01.jpeg.jpeg`. Ordinary uploads and startup work without that image. Factory data belongs outside Git.

## Checks

```sh
python -m pytest -q tests
(cd backend && python -m pytest -q tests)
(cd frontend && npm exec -- tsc -b)
npm --prefix frontend run build
npm --prefix frontend run lint
docker compose config --quiet
```

The build includes TypeScript checking. The lint command runs ESLint against the source and configuration. The root private-fixture test skips when that authorized image is absent. Backend tests use an isolated synthetic JPEG if no local fixture is installed.

See the [full-stack architecture](docs/architecture/FULL_STACK_ARCHITECTURE.md), [migration report](docs/implementation/PHASE_00_1_REPORT.md), and [GitHub checklist](docs/implementation/GITHUB_READINESS_CHECKLIST.md).
