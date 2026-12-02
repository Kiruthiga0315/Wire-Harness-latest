# Phase 01.1 ground-truth review workflow

Phase 01.1 uses the existing dataset CLI, manifest, annotation schema and station decode. The command reads the same private ZIPs by manifest path, verifies source and JPEG hashes and exports each selected decode at its full resolution. It requires the Phase 01 quality, scene, similarity, identity, partition and benchmark artifacts. The saved graph evidence is reused only with matching service hashes, engine settings and dependency versions.

```sh
export PYTHONPATH=backend
python3 -m app.dataset prepare-review
python3 -m app.dataset prepare-review --include "$image_id"
python3 -m app.dataset validate annotations --input data/phase01-private/phase01-1/roi-background-review.json
```

Repeat `--include` to add more captures. Keep the recorded review queue or reuse its added IDs when rerunning an expanded set. The CLI preserves saved review annotations and adds empty annotation records for new captures. Use `--private-dir` before the subcommand if the Phase 01 inputs are elsewhere. All generated review files are written inside its `phase01-1` directory.

## Selection and package

Selection takes the minimum and maximum of mean luma, decoded highlight clipping, baseline occupancy and graph node count within each gain archive. It adds the documented visual scene examples and both members of the closest perceptual pair for each gain combination that has a candidate. The output retains a reason for each selection and collapses repeated selections of the same image. This is a purposive review queue. It supports comparing varied conditions and inspecting candidate related captures, with no dataset prevalence or statistical coverage estimate.

| Private file | Contents |
|---|---|
| `review-queue.json` | Selected image IDs, gain labels and selection evidence |
| `identity-review.json` | Unresolved images and partition roles, candidate filename groups, exact/pixel duplicate evidence, perceptual pairs |
| `roi-background-review.json` | Version 1 annotation records with the draft geometry and remaining unannotated coverage |
| `mask-review/index.json` | Per-image source and mask paths, diagnostics, evaluation status and baseline provenance |
| `mask-review/<image_id>/<image_id>.png` | Lossless display of the station-decoded archive JPEG at the original dimensions |
| `mask-review/<image_id>/baseline-mask.png` | Binary output of the existing segmentation service at full resolution |
| `mask-review/<image_id>/diagnostic-overlay.png` | Source overlay showing retained foreground in green, closing additions in amber, area rejection in blue and border rejection in magenta. Yellow rings mark endpoint candidates and white rings mark junction candidates. A later rejection color takes precedence over an earlier closing addition. |
| `boundary-topology-observations.json` | Measured crop evidence and provisional observations with image IDs and source-coordinate windows |
| `reproducibility-verification.json` | Phase 01.1 repeat package digests |

## Review in LabelMe

1. Open the matching source PNG from the package in offline LabelMe. Keep its dimensions and filename. Review the original scene before enabling the baseline overlay. Work at source resolution for thin wires and occlusion boundaries.
2. Use polygon labels `inspection_roi`, `fixture_board`, `background_exclusion`, `non_target_harness`, `harness_foreground`, `ambiguous_region` and `occluded_region`. Draw holes in the foreground as `harness_foreground_hole` polygons contained in the foreground union. Use a line or linestrip for `frame_boundary_wire` and place one vertex in the outermost source pixel band. Use real image content and approved target instructions for geometry.
3. Save locally and use the adapter below. The import binds geometry to the manifest ID and source dimensions, preserves the source coordinates and records a SHA-256 of the canonical LabelMe JSON as provenance. Foreground polygons are rasterized with OpenCV fixed-point coordinates and inclusive boundaries. Their union less holes becomes a row-major RLE mask. All imported features start provisional.
4. Merge the imported record locally into `roi-background-review.json`, retaining existing independent sign-off records. An authorized reviewer supplies a new human annotation or confirms and corrects the geometry after inspecting the source. Record the human reviewer, evidence source, approval record, known visibility, annotation version and coverage. The validator requires signed evidence and human origin for verified features. Keep mask drafts and baseline results out of verified labels.
5. Validate the entire annotation document, then rerun `prepare-review`. Use `--annotations "$private_review_json"` to evaluate a separate annotation revision without replacing the saved review document.

```sh
export PYTHONPATH=backend
python3 -m app.dataset export-image "$image_id"
python3 -m app.dataset import-labelme "$image_id" "$labelme_json"
python3 -m app.dataset validate annotations --input "$private_review_json"
python3 -m app.dataset prepare-review --annotations "$private_review_json"
```

The import is written as `annotation-import-<image_id>.json` inside the private directory. The export command is optional for images already in the mask package. Both use the same stem and station-oriented geometry. For mask review and approval rules see the [ROI verification protocol](ROI_VERIFICATION_PROTOCOL.md).
