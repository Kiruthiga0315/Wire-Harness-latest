# Phase 01 test results

Verified on 2 December 2026, macOS arm64, Python 3.11.9 and Node 24.13.0 with npm 11.6.2. Python test databases were isolated SQLite files. The source-only snapshot was made from `git archive HEAD`, with the new Phase 01 source and tests copied in for the final run. The authorized fixture variant used a 9Gain ZIP member placed at the existing test fixture location in the isolated copy.

## Regression and startup

| Command | Result |
|---|---|
| `python3 -m pytest -q -p no:cacheprovider tests` at root and `(cd backend && python3 -m pytest -q -p no:cacheprovider tests)` before Phase 01 edits | 15 root and 30 backend passed with the historical local fixture. Source-only reproduced 14 root passes, one expected private-fixture skip and 30 backend passes. |
| `python3 -m pytest -q -p no:cacheprovider tests/test_phase01_dataset.py` | 16 passed. The first determinism run found that Pillow's corruption error could embed an in-memory object address. The manifest now records a stable header failure and the rerun passed. |
| `"$native_python" -m pytest -q -p no:cacheprovider tests` at root and backend, final source-only copy | 30 root + 30 backend passed, one expected root skip. |
| Same final commands with the authorized ZIP capture as the isolated existing fixture | 31 root + 30 backend passed. |
| `"$native_python" -m pip check` in the isolated declared environment | No broken requirements. The workstation's shared interpreter separately reported a pre-existing Streamlit/Starlette version conflict. The application and Phase 01 code do not import Streamlit. |
| `npm ci --offline --cache "$HOME/.npm"`, `npm run lint`, `npm exec -- tsc -b`, and `npm run build` in isolated frontend | Passed. The initial workspace lint attempt lacked an installed ESLint binary. The locked install in the isolated source copy restored the expected toolchain and all three checks passed. |
| `python3 run.py --check` and `docker compose config --quiet` | Both passed. Docker runtime and camera hardware were outside this run. |
| `DATABASE_URL="sqlite:///$parity_db" PYTHONPATH=backend python3 /private/tmp/wh001-compare.py after` | Three archived cases returned HTTP 200. Recorded summary values match, ignoring generated request ID, timestamp and runtime. The annotated PNG SHA-256 matches in each case. |
| `curl -fs http://127.0.0.1:5183/live` and `curl -fs http://127.0.0.1:8013/api/health` against isolated Vite and Uvicorn | Live startup checks passed with a connected database. Local socket binding required loopback permission. A first probe used `/health` and returned 404, then the `/api/health` probe passed. |
| Browser workflow with the ZIP capture | The existing script received HTTP 200, then Chromium evicted the large body from its inspector cache. An interception retry returned HTTP 422 for its forwarded multipart body. A temporary replay with the same assertions captured a clone of the real fetch response in the page and passed. It exercised upload, original/annotation toggle, same-ID reports, CSV/JSON/PNG downloads, print/PDF, connection-error handling and mobile width. No repository test or application file was changed. |

All synthetic images used by the new tests are isolated. The tests cover ZIP member handling, archive budgets, corruption, digests, EXIF and missing metadata, rerun determinism, duplicate detection, quality metrics, geometry, proposal provenance, identity and split integrity, benchmark failures, metric calculations, missing ground truth, and private output configuration.

The successful browser replay ran `python3 tests/browser_zip_response_capture.py data/test_images/harness_sample_01.jpeg.jpeg --station http://127.0.0.1:5183` inside the isolated copy. Vite used `VITE_API_BASE_URL=http://127.0.0.1:8013 node node_modules/vite/bin/vite.js --host 127.0.0.1 --port 5183` from frontend. Uvicorn used `FRONTEND_URL=http://127.0.0.1:5183 python3 -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8013` from the isolated root with a temporary SQLite database.

## Dataset and protection checks

| Check | Result |
|---|---|
| `PYTHONPATH=backend python3 -m app.dataset scan "$archive_dir/Images 6Gain.zip" "$archive_dir/Images 7Gain.zip" "$archive_dir/Images 9Gain.zip"` | 486 indexed and decoded, 492 non-image entries excluded. |
| Independent repeat via `PYTHONPATH=backend python3 -m app.dataset --private-dir data/phase01-private/reproducibility scan "$archive_dir/Images 6Gain.zip" "$archive_dir/Images 7Gain.zip" "$archive_dir/Images 9Gain.zip"` | All eight scan artifacts matched byte-for-byte, including the manifest, quality data, similarity queue, distribution plot and three contact sheets. |
| `PYTHONPATH=backend python3 -m app.dataset prepare`, then `validate identities`, `validate annotations`, `validate factory-references`, `split`, and `evaluate` with the same CLI prefix | 486 identity and 486 annotation records validated. Zero reference entries. All 486 captures unassigned. Evaluation returned `NOT_EVALUATED`. |
| `PYTHONPATH=backend OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python3 -m app.dataset benchmark --workers 6` | Equivalent six-worker run executed with `PYTHONPATH=backend OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python3 /private/tmp/wh01-benchmark.py`, calling the same benchmark entry point. 486/486 processed, 0 failed. The CLI rerun with `--start 355 --limit 2 --workers 2` matched both repeated evidence records apart from runtime. |
| `shasum -a 256 frontend/src/pages/{Dashboard,Cameras}Page.tsx` | Dashboard `bb1d68d3c55b95a69d979c3d1da9f307866d61a51346f4be19c8713260b43389`. Cameras `02d95d0e6e557ef4ce1c61174f8c66fde8548d9e4c5febefe7589d6b14461a78`. Both match sign-off. |
| `shasum -a 256 "$archive_dir"/Images\ *Gain.zip` | All three SHA-256 values match the access-controlled authorized inventory before and after processing. Original image bytes remain intact within the verified archives. |
| `git diff --check`, `git diff HEAD --quiet -- backend/app/services backend/app/api backend/app/schemas frontend`, `git diff --cached --name-only`, `git check-ignore data/phase01-private/manifest.json docs/dataset/IMAGE_DATASET_INVENTORY.md` | Diff whitespace and preservation checks passed. Staged index empty. Both private paths ignored. |

The [Phase 01 report](PHASE_01_REPORT.md) gives the dataset counts, aggregate results and remaining approval gates. [Owner CLI commands](../dataset/DATASET_SCHEMA.md)
