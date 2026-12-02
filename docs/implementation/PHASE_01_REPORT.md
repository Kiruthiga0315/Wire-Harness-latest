# Phase 01 report

**Phase 01 is PARTIAL.** The ZIP inventory and software foundation are complete. Factory-confirmed identities, independently reviewed annotations, a leakage-controlled evaluation split, and authorized factory references remain open. All engineering algorithm, API and frontend sources match baseline commit `1c946aeff4a813a7bc0403b34fbb77fd2abc0609`.

## ZIP inventory

| Archive group | ZIP entries | Excluded directories and macOS metadata | JPEGs indexed | Decoded | Decode failures |
|---|---:|---:|---:|---:|---:|
| 6Gain | 348 | 175 | 173 | 173 | 0 |
| 7Gain | 366 | 184 | 182 | 182 | 0 |
| 9Gain | 264 | 133 | 131 | 131 | 0 |
| Total | 978 | 492 | 486 | 486 | 0 |

All 486 captures decoded at 3088 × 2064 with three 8-bit channels. Embedded EXIF, acquisition timestamp and orientation were unavailable on all 486. The gain labels come from archive names. Camera settings, physical gain units and cross-gain acquisition equivalence remain unverified. The authorized private inventory recorded the same image counts and SHA-256 values for all three original archives. The separate photos and screenshot are outside the analysis and reference scope. The temporary discovery preview made before that scope correction was removed.

## Image quality and scene observations

Values are medians of per-image measurements within each archive. Percentages are pixel fractions multiplied by 100.

| Group | Mean luma | Luma SD | P95–P05 | Bright ≥240 | Highlight at 255 | Any BGR at 255 | Laplacian variance | Median-filter residual MAE |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 6Gain | 122.09 | 63.08 | 181 | 1.80% | 0.325% | 1.63% | 94.51 | 1.187 |
| 7Gain | 127.75 | 64.94 | 189 | 2.97% | 0.63% | 2.70% | 101.30 | 1.229 |
| 9Gain | 138.79 | 69.16 | 203 | 8.63% | 2.13% | 5.88% | 114.69 | 1.300 |

The median luma within frames was 114.0, 119.5 and 131.0. The between-image 5th–95th percentile ranges of mean luma were 118.40–124.84, 123.82–130.77 and 133.68–142.88. Median shadow endpoint clipping was 0% to the displayed precision in all groups. The same archive that is brightest also has the highest decoded highlight clipping, edge density and median-filter residual. Scene content, exposure and framing can influence these statistics. The quality queue has 104 provisional flags involving 94 unique images. [Definitions and limitations](../dataset/IMAGE_QUALITY_METRICS.md)

The contact sheets contain 72 previews, 24 per group. They show fixture pins, clamps or holders, board labels and markings, shadows, glare, background machinery, multiple fixture panels, wiring cut by image boundaries, projected wire overlaps, and people obstructing wiring in some frames. The private scene review links example images to these observations. The target and number of physical harnesses, low-contrast sections, tape colors, stickers, terminal or connector classes and exact occlusion boundaries need source-resolution review. There are no dataset-wide condition prevalence estimates or ROI labels.

## Duplicate review and identity

There are zero byte-identical captures and zero identical station-decoded pixel groups. The 256-bit difference hash found zero pairs at distance ≤5 and 27 at distance ≤20. The nearest distance is 12 overall and 13 across gain labels using the current implementation. The historical screen recorded a nearest distance of 10 overall and the same zero pairs at distance ≤5. Of the 27 provisional pairs, 2 are within 7Gain, 9 link 6Gain and 7Gain, 5 link 6Gain and 9Gain, and 11 link 7Gain and 9Gain. All 27 fit the bounded review queue. The filename pattern suggests 2, 4 and 1 candidate capture groupings in 6Gain, 7Gain and 9Gain, respectively. There are zero independently verified specimens, sessions and cross-gain pairings. Physical specimen, variant, fixture, drawing and approved reference IDs remain unknown.

All 486 annotation records have unannotated coverage and no geometry. The registry has zero in-scope engineering documents, approved masters or verified instructions. Reference conflicts cannot be assessed. The split has zero eligible verified groups, and all 486 images are unassigned. [Annotation protocol](../dataset/ANNOTATION_PROTOCOL.md) · [Split policy](../dataset/DATASET_SPLIT_POLICY.md)

## Existing engine benchmark

Medians of successful frame results at the original resolution. Runtime is the engine’s wall time on a six-worker run.

| Gain | Processed | Failed | Occupancy | Endpoints | Junctions | Branches | Nodes | Unresolved segments | Centreline (px) | Runtime (s) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 6Gain | 173 | 0 | 2.001% | 108 | 54 | 125 | 148 | 1 | 5,951.1 | 9.29 |
| 7Gain | 182 | 0 | 2.808% | 119 | 64 | 145 | 168 | 1 | 7,065.3 | 10.71 |
| 9Gain | 131 | 0 | 2.805% | 121 | 65 | 147 | 169 | 1 | 7,408.0 | 10.32 |

The baseline processed 486 of 486 captures with 0 failures. Engine 0.2.0 used the signed-off default variant and settings (minimum component area ratio 0.0002, closing kernel 7, closing iterations 2, junction cluster radius 6, and existing unused detector confidence setting 0.5). Runtime used OpenCV 4.13.0, NumPy 2.4.6, Pillow 12.2.0 and scikit-image 0.26.0. Candidate counts and occupancies are unpaired and can include fixture or background structures.

Each successful record is engineering characterization with factory status `NOT_EVALUATED`. Accuracy is also `NOT_EVALUATED` in all five domains. There are no verified foreground masks, feature locations, graphs, calibrated measurements or tape, sticker and terminal labels. Color ROI evidence requires an independently defined ROI and was outside this benchmark.

## Acceptance gates

| Gate | Result |
|---|---|
| A. Baseline preservation | PASS. Engineering implementation and protected frontend hashes match baseline. The three archived parity cases match the recorded summaries and annotated PNGs. |
| B. Dataset integrity | PASS. All three archive hashes and 486 decoded captures match the authorized inventory counts. Original ZIPs were opened read-only. |
| C. Image characterization | PASS. All 486 captures have measured quality records, with gain summaries, distribution plots and a provisional review queue. |
| D. Identity integrity | PASS for evidence handling. All physical specimen identities remain unresolved. |
| E. Ground-truth integrity | PASS for schema and validation. Independent ground-truth coverage is pending. |
| F. Leakage control | PENDING. All images are unassigned until the factory verifies related capture groups. |
| G. Baseline benchmark | PASS. All 486 original-resolution captures were characterized using the preserved engine. 0 processing failures. |
| H. Evaluation integrity | PASS. Unsupported accuracy is reported as `NOT_EVALUATED`. |
| I. Privacy | PASS for the reviewed working tree. The private outputs, local inventory and original data are outside the proposed source change set. |
| J. Regression | PASS. See [test results](PHASE_01_TEST_RESULTS.md). |
| K. Phase 02 readiness | PENDING for controlled evaluation. Existing captures and provisional scene observations support exploratory planning. Verified target ROIs, reviewed labels and a leakage-controlled partition are still required. |

## Factory work remaining

- Confirm a specimen/session crosswalk, part numbers, revisions, camera and fixture identity and capture settings. Verify related captures before approving split counts and locking a final holdout.
- Review target ROIs and exclusions first, followed by foreground masks, visible terminal and node locations, connectivity, paths, tape classes and stickers. Record appropriate ambiguity and independent sign-off.
- Provide authorized engineering references with revision and applicability, resolve any conflicts, and establish calibration and traceable measurement methods before physical accuracy is reported. Factory quality must approve matching tolerances before a later acceptance phase.

## Complete changed-file list

- `.gitignore`
- `backend/app/dataset/__init__.py`
- `backend/app/dataset/__main__.py`
- `backend/app/dataset/annotation_io.py`
- `backend/app/dataset/benchmark.py`
- `backend/app/dataset/characterize.py`
- `backend/app/dataset/evaluate.py`
- `backend/app/dataset/ingest.py`
- `backend/app/dataset/metrics.py`
- `backend/app/dataset/records.py`
- `tests/test_phase01_dataset.py`
- `docs/dataset/DATASET_SCHEMA.md`
- `docs/dataset/IMAGE_QUALITY_METRICS.md`
- `docs/dataset/ANNOTATION_PROTOCOL.md`
- `docs/dataset/SPECIMEN_IDENTITY_PROTOCOL.md`
- `docs/dataset/DATASET_SPLIT_POLICY.md`
- `docs/dataset/FACTORY_REFERENCE_PROTOCOL.md`
- `docs/dataset/BASELINE_EVALUATION_METHOD.md`
- `docs/implementation/PHASE_01_REPORT.md`
- `docs/implementation/PHASE_01_TEST_RESULTS.md`

Private artifacts remain under the ignored `data/phase01-private/` location. Git's staged index is empty. No commit, push, or Phase 02 implementation was performed. The [owner's CLI commands](../dataset/DATASET_SCHEMA.md) use the existing Python environment and read the ZIP members in memory. The implementation follows Ponytail's reuse and explicit validation guidance. [Ponytail](https://github.com/DietrichGebert/ponytail)

## Phase 01.1 follow-up

Phase 01 remains **PARTIAL**. Phase 01.1 added source-aligned review artifacts, an expandable 34-frame queue, and provisional ROI and related geometry. Independently verified ground truth and a leakage-controlled split are still pending. Accuracy remains `NOT_EVALUATED`. [Phase 01.1 report](PHASE_01_1_REPORT.md)
