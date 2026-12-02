# Phase 01 dataset schema and commands

Run from the repository root with Python 3.11+ and the existing development requirements. The standalone CLI uses the application's Pillow/OpenCV decoder, NumPy, and SciPy through the existing scikit-image dependency. It has no database, web server or model dependency.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements-dev.txt

export PYTHONPATH=backend
archive_dir='../Wire Harness-images'
python -m app.dataset scan "$archive_dir/Images 6Gain.zip" "$archive_dir/Images 7Gain.zip" "$archive_dir/Images 9Gain.zip"
python -m app.dataset prepare
python -m app.dataset validate identities
python -m app.dataset validate annotations
python -m app.dataset validate factory-references
python -m app.dataset split
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -m app.dataset benchmark --workers 6
python -m app.dataset evaluate
```

Supply `--private-dir PATH` before the subcommand to use another location. The default is `data/phase01-private/`, which Git ignores. A custom location must be inside the ignored Phase 01 subtree or outside detected worktrees. Use a locally access-controlled directory. Each completed file is published with an atomic rename. Separate the input and output trees and use distinct private directories for independent scans. Review files containing existing annotations or identities are preserved and validated by `prepare`.

| Private output | Version 1 contents |
|---|---|
| `manifest.json` | Source ID, local path, ZIP SHA-256, entry counts and exclusions, inferred gain label, and per-image records. Each image includes a stable ID, private member path, SHA-256, byte length, decoded format, encoded mode/size/channel evidence, station dimensions/channels/bit depth, EXIF, orientation, raw DateTimeOriginal, provenance and error state. |
| `quality.json`, `quality-review.json` | Per-image measurements and gain summaries. Tail-based review queue with limits, measured values and a provisional state. |
| `similarity.json` | Byte and station-pixel duplicate groups, perceptual method/threshold, exact qualifying-pair count and bounded review list. |
| `quality-distributions.png`, `contact-*.png` | Distribution plots and source-derived thumbnails. An ID prefix identifies each thumbnail. |
| `scene-review.json` | Manual contact-sheet observations for this dataset, including example IDs and conditions that need source-resolution review. |
| `identities.json`, `annotations.json`, `factory-references.json` | Versioned JSON envelopes with a `records` array. Pydantic definitions enforce the schema. |
| `partition.json` | Configuration, eligible verified group count, per-image assignments and role coverage by gain and verified product variant. |
| `benchmark*.jsonl`, `benchmark*-summary.json` | One record per attempted capture, engine source hashes, exact resolved options, dependency versions, timing and aggregate evidence. |
| `evaluation.json` | Evaluation coverage, unscored input reasons, and per-domain metrics or `NOT_EVALUATED`. |
| `archive-verification.json`, `*-reproducibility-verification.json` | Phase 01 verification records for the original ZIP digests, independent scan artifact comparisons and repeated engine evidence. |

A source ID hashes the source basename with a schema-specific prefix. An image ID hashes the source ID, member path and encoded byte digest. Reopening the same source or moving it to another parent directory keeps its IDs. Renaming a source or member changes the associated IDs. Source aliases with the same basename are rejected within one scan. Distinct member occurrences are kept for provenance even when byte or pixel content is identical. A read failure has an explicit error and a null byte digest if the bytes could not be read. If bytes become available later, obtain the new ID from a fresh scan.

ZIP handling is read-only. ZIP32 must be single-disk with a bounded central directory. Member paths, encryption flags, symlinks, repeated names and archive budgets are checked before reading image data. JPEG and PNG candidates are read one at a time with the station's 15 MiB limit, decode bounds of 12,000 px per side and 40 MP, and minimum input dimensions of 16 × 16. The ZIP/directory inventory budget is 5,000 entries and 4 GiB per source. The combined scan caps at 5,000 image records. A ZIP contains no extracted members on disk. macOS resource forks are excluded. Directory mode recursively discovers JPEG/PNG candidates and skips symlinks. Malformed or unreadable image candidates are recorded as failed.

EXIF comes from the embedded file, with no independent camera verification. Encoded dimensions and orientation metadata describe the file. Width and height used by coordinates come from the EXIF-transposed station decode. The EXIF capture timestamp retains its raw camera text and any offset is present only where an EXIF offset tag exists. Acquisition time and gain units remain unknown when supporting camera metadata is absent.

For the approved scope of the Phase 01 run and aggregate results, see [Phase 01 report](../implementation/PHASE_01_REPORT.md).
