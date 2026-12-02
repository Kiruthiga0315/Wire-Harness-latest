# Baseline benchmark and evaluation

The benchmark runs the existing `InspectionEngine.inspect_harness` using the station's canonical upload decoder and its default engineering settings unless an override is explicitly supplied. Resolved values, variant, engine version, service source hashes and software versions are recorded. The result records native-resolution evidence and status for every attempted input, including failed reads, hash mismatches, decode failures and engine exceptions. No large per-image overlay is saved.

Occupancy is the engine's `M-OCCUPANCY` record in percent. Endpoint and junction counts come from the extracted candidate coordinates, branch and node counts from the graph, and unresolved segments from `graph.unresolved_segment_count`. Centreline is the existing 8-connected weighted skeleton length. Branch and path records retain the existing exposed pixel-valued measurements and endpoint references. Runtime is the engine's internal wall time and excludes decoding, file I/O and result serialization. Compare runtime only under comparable machine load and worker settings. Concurrency and time variation do not change the meaning of a processed record.

```sh
export PYTHONPATH=backend
# Count is optional. This example characterizes a bounded range of manifest rows.
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -m app.dataset benchmark --start 0 --limit 25 --workers 4
python -m app.dataset evaluate --predictions "$prediction_json" --config "$evaluation_json"
```

The full default run covers the complete manifest. Use `--start` and `--limit` for separately published batches, and `--workers` (1–8) for bounded concurrent frames. A full run can take many minutes because it uses the existing full-resolution graph extraction. Use the same worker count and decoder/library versions for a timing repeat. Pixel statistics and graph coordinates are reproducible for fixed inputs and software. Timings are measured anew. Supported application outputs can be mapped into the private prediction format as needed. The current engine's graph candidates cannot be used as reviewed references.

| Metric domain | Ground truth and calculation |
|---|---|
| Segmentation | Full-image verified binary mask coverage. Report IoU `TP/(TP+FP+FN)`, Dice `2TP/(2TP+FP+FN)`, precision `TP/(TP+FP)`, recall `TP/(TP+FN)`, and false foreground rate `FP/(FP+TN)`. Each denominator of zero yields null. |
| Feature localization | Only the same point type is matched, with verified coverage and an explicit finite pixel tolerance. One-to-one Euclidean matching first maximizes the number of eligible pairs, then minimizes total distance. A cost-matrix size cap of 2,000 points per side per image keeps evaluation bounded. Report signed and absolute count errors, pair distances and mean error, matched/unmatched counts, precision and recall. |
| Graph topology | Match mathematical nodes with the same localization policy. Compare undirected edge multisets after matching both endpoints. Report precision and recall, edge intersection over union as connectivity agreement, and unmatched edge endpoints and the available engine unresolved segment count. Semantic branch connectivity uses its own annotation type. |
| Measurements | Pair the same image, quantity and case ID in the same unit. Report signed prediction minus reference bias, absolute errors, MAE, RMSE, and per-case absolute relative error when the reference is nonzero. A physical comparison requires an independently reviewed reference and both reference and prediction calibration records. Station lengths use pixels. |
| Tape, sticker and terminal identity | Compare independently reviewed aligned cases tagged by domain. Report reference/prediction confusion counts and per-class precision and recall. Unknown and ambiguous predictions are explicit, and uncertain reference classes are excluded from scoring. A reviewed `NO_OBJECT` case can represent a known negative. |

The prediction file is a version 1 records envelope. A row may carry `foreground_rle`, `points` keyed by annotation type, `graph_edges` as pairs of zero-based predicted graph-node indices, `graph_unresolved_segments`, `measurements` keyed by case ID with value/unit/calibration fields, and `classifications` keyed by case ID. The evaluation config is a JSON object with optional `localization_tolerance_px` and `tolerance_review_record`, plus reviewed `measurements` and `classifications` case lists. See `backend/app/dataset/evaluate.py` for the checked fields. Use explicit reviewed coverage and preserve the private reference provenance when exporting. Factory quality must approve tolerances separately before a later production acceptance workflow.

A benchmark with no verified annotation or physical reference produces characterization and returns `NOT_EVALUATED` for accuracy. Graph candidates, uncalibrated lengths, processing completion and color ROI behavior do not establish factory inspection performance.
