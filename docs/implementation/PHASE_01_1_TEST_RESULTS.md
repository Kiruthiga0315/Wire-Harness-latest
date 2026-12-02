# Phase 01.1 test results

Verified on 2 December 2026 using Python 3.11.9, Node 24.13.0 and npm 11.6.2. Local HEAD at entry was `1c946aeff4a813a7bc0403b34fbb77fd2abc0609`. The working tree already contained the full Phase 01 source and reports as untracked additions plus the Phase 01 `.gitignore` edit. Its staged index was empty. That work was preserved. The remote page could not be inspected, and the local checkout was used throughout.

## Regression

Commands below use an isolated temporary SQLite database. Source-only tests ran in a Git archive of the baseline with the local dataset source and tests copied into it. The with-fixture checks used a JPEG from an authorized ZIP in the isolated test location.

| Exact command | Outcome |
|---|---|
| Before edits, `python3 -m pytest -q -p no:cacheprovider tests` at root and `(cd backend && python3 -m pytest -q -p no:cacheprovider tests)` | 31 root plus 30 backend passed. |
| `python3 -m pytest -q -p no:cacheprovider tests/test_phase01_1_review.py` | Seven focused tests passed. |
| After edits, same root and backend commands, source-only | 37 root and 30 backend passed, with one expected root fixture skip. |
| After edits, same root and backend commands with ZIP fixture | 38 root and 30 backend passed. |
| `npm run lint`, `npm exec -- tsc -b`, and `npm run build` from the isolated frontend with the lockfile dependencies | All passed. |

The added tests cover exact coordinate geometry and boundary polylines, LabelMe provenance and raster holes, mask RLE, independent reviewer validation, missing coverage, ambiguous pixel exclusion, known-negative regions, segmentation metrics, deterministic selection and unresolved related-image handling. All test-generated imagery was isolated.

## Private artifact validation

| Exact command | Outcome |
|---|---|
| `PYTHONPATH=backend python3 -m app.dataset prepare-review` | 34 baseline packages, zero independent scores, `NOT_EVALUATED`. |
| `PYTHONPATH=backend python3 -m app.dataset validate annotations --input data/phase01-private/phase01-1/roi-background-review.json` | 34 records validated. |
| `PYTHONPATH=backend python3 /private/tmp/wh011-verify-repeat.py` | Repeated the package command and matched all 105 compared artifacts by SHA-256. The verification JSON records the digests. |
| `git diff --check`, `git diff --cached --name-only`, and `git check-ignore data/phase01-private/phase01-1/roi-background-review.json` | Source review clean, staged index empty, factory artifact paths ignored. |

## Preservation hashes

Run `shasum -a 256 frontend/src/pages/{Dashboard,Cameras}Page.tsx backend/app/services/{harness_segmentation_service,harness_graph_service,inspection_engine}.py` from the root.

| File | Unchanged SHA-256 |
|---|---|
| DashboardPage.tsx | `bb1d68d3c55b95a69d979c3d1da9f307866d61a51346f4be19c8713260b43389` |
| CamerasPage.tsx | `02d95d0e6e557ef4ce1c61174f8c66fde8548d9e4c5febefe7589d6b14461a78` |
| harness_segmentation_service.py | `5e69538614a255d38f86e367d0402dbe2b000a111db3abcf40cac4311680f358` |
| harness_graph_service.py | `80488f5359bdcc6ce41e40e43e5b0d6db4a986ff6c2b09c6e51a4986202b8265` |
| inspection_engine.py | `c60c9529e373d6efa4babba8dd3aea530b6c4c5e5bdc13dfbdcf506f736b3d73` |

The three original ZIP hashes matched the authorized Phase 01 manifest. The frontend, segmentation, graph, API and engine tree had zero diffs against local HEAD. No data or code was staged, committed, pushed or merged.
