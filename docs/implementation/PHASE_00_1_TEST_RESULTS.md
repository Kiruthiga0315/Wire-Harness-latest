# Phase 00.1 test results

Verified 2 December 2026 on macOS arm64, Python 3.11.9, Node 24.13.0 and npm 11.6.2. Commands ran in isolated copies with a temporary SQLite database and no writes to original images.

| Stage | Command | Result |
|---|---|---|
| Before edits | `python -m pytest -q -p no:cacheprovider tests` at root, then at backend | 14 and 21 passed, respectively |
| Before edits | `npm run build` in frontend, `docker compose config --quiet` at root | Both passed |
| Clean backend install | `python3 -m venv .phase001-native`, `.phase001-native/bin/python -m pip install -r requirements-dev.txt`, then `-m pip check` | Install passed; no broken requirements; interpreter has no Streamlit module |
| After migration, with authorized local fixture | `python -m pytest -q -p no:cacheprovider tests` at root and at backend | 15 root and 30 backend passed, 0 failures |
| Source-only staging copy | Same root and backend test commands | 14 root passed, 1 private fixture test skipped as intended. All 30 backend tests passed using test-only JPEG substitute where required |
| Frontend | `npm ci --offline --cache "$npm_cache"` in source-only frontend, `npm exec -- tsc -b`, `npm run build` | Locked install, independent TypeScript check, and build passed. Offline install does not constitute a fresh advisory assessment |
| Frontend lint | `npm run lint` | Launch failed, `eslint: command not found`. Lint assertions **NOT RUN** |
| Launcher and Docker | `python run.py --check`, `docker compose config --quiet` | Both passed. Docker PostgreSQL runtime **NOT RUN** |
| Browser | Local Uvicorn + Vite on loopback, Chromium Playwright workflow | Uploaded original and loaded configured sample, received real response, switched annotation/original, verified same-ID report and downloaded CSV/JSON/PNG, stopped backend and verified explicit failure, verified mobile fit at 390 px and reset after reload |
| Archive comparison | Python baseline engine, then multipart POST to `/api/inspections/process` on the same JPEG bytes and default options | All 3 returned HTTP 200, exact normalized summary equality excluding ID/time/runtime, and byte-identical PNG annotation |

The first browser attempt was denied loopback bind by the sandbox. It passed with loopback permission. A temporary copy also retained the deleted Streamlit test during the first clean run. After synchronizing that copy to reflect the deletion, the root suite passed without the dependency.

The two retired Streamlit AppTest checks are replaced by FastAPI upload schema + protected source checks and the browser upload/viewport workflow. Legacy mock/report API assertions are unchanged and run on isolated characterization routers. New tests cover actual upload and parsing, corrupt/empty/unsupported images, coordinates, pixel units, export consistency, CORS, calibration unavailability, ROI scope and HTTP 410 for retired mock routes. The optional browser regression also passed via `python3 tests/browser_workflow.py "$authorized_image" --station http://127.0.0.1:5178` against local services. It reproduces a network failure by aborting the upload request. A separate browser run stopped FastAPI to confirm the same error with the service down.

## Real archive outputs

One filename-sorted capture from each ZIP was chosen to verify migration parity with identical default options. The member names are retained in the access-controlled local Phase 00 manifest. Runs used 3088 × 2064 JPEGs and emitted engineering evidence with overall NOT_EVALUATED and zero validated detections.

| Gain archive | Occupancy | Candidate endpoints | Junction candidates | Resolved branches | Uncalibrated centreline |
|---|---:|---:|---:|---:|---:|
| 6Gain | 7.963% | 359 | 307 | 616 | 28248.0226 px |
| 7Gain | 2.838% | 124 | 70 | 154 | 6862.6841 px |
| 9Gain | 2.425% | 106 | 52 | 119 | 6977.9175 px |

These frames can show multiple fixture panels and background objects. Counts are graph candidates. The captures have no verified common specimen, and the differences cannot establish the effect of gain. Archive samples used default options without a verified colour ROI. The ROI integration was verified separately on an isolated synthetic image. Production measurements, detector accuracy, colour thresholds and factory verdicts **NOT RUN**.

## Final baseline freeze validation

The closure reran the checks on macOS arm64 with Python 3.11.9, Node 24.13.0 and npm 11.6.2. The rows above are earlier migration observations.

| Command | Closure result |
|---|---|
| `python -m pytest -q -p no:cacheprovider tests` from root and backend, isolated authorized local fixture | 15 root + 30 backend passed |
| Same commands from source-only snapshot | 14 root + 30 backend passed, 1 expected private-fixture skip |
| `python -m pip install -r requirements-dev.txt`, `python -m pip check`, `python run.py --check` | Clean install, no broken Python requirements, Streamlit absent, launcher check passed |
| `npm ci`, `npm run lint`, `npm exec -- tsc -b`, `npm run build` in frontend | Passed. ESLint reported no violations |
| `npm audit --json` and `npm audit --omit=dev --json` in frontend | Before compatible fixes each scan reported 3 high and 1 moderate affected dependency entries. After fixes both reported zero known findings |
| `docker compose config --quiet` | Passed. PostgreSQL runtime and Windows execution remain unverified |
| `python3 tests/browser_workflow.py "$authorized_image" --station http://127.0.0.1:5178` | Real local FastAPI/Vite on macOS. One upload through report viewing, downloads and print. Exports verified against the response, original/annotation toggle verified, browser print invoked and headless PDF rendered, connection failure explicit, responsive fit and report clearing verified. The same browser workflow passed on the source-only snapshot with an authorized upload supplied from outside it. Native print dialog not exercised |
| `PYTHONPATH=backend python /tmp/wh001-compare.py after` in isolated copy against recorded Phase 00.1 baseline | All three unchanged JPEG inputs returned HTTP 200. Normalized summaries matched apart from request ID, timestamp and runtime. Annotated PNG bytes matched. The temporary comparison script uses local archive paths and is not staged |

### Dependency review

There was no committed ESLint configuration or installed ESLint dependency. The restored development toolchain uses ESLint 10.16.0, @eslint/js 10.0.1, typescript-eslint 8.74.0 and eslint-plugin-react-hooks 7.1.1, with recommended JS/TypeScript rules and React Rules of Hooks and exhaustive dependency checks. The TypeScript lock remains 6.0.3. [TypeScript ESLint compatibility](https://typescript-eslint.io/users/dependency-versions/)

The registry confirmed affected runtime dependency entries for React Router and React Router DOM (transitive). Vite is used for development and build, and source-map-js is a transitive dependency of that toolchain. Both also appeared in the omit-dev audit because Vite is declared under dependencies in this repository. This classification describes application usage and does not establish reachability of each advisory. The compatible lockfile fixes moved React Router and React Router DOM from 7.18.2 to 7.18.7, Vite from 8.2.1 to 8.4.1 and source-map-js from 1.2.1 to 1.3.0, along with dependency resolution required by those fixes. No forced fix was used. The final zero result reflects known npm registry advisories on the locked tree at verification time.
