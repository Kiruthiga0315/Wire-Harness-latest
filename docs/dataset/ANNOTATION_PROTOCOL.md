# Annotation protocol

Start with `python -m app.dataset prepare` and retain the original manifest. Records use `schema_version: 1` and an `annotation_version` per image. Each image record carries its station-decoded width and height. Coordinates are zero-based `[x, y]`, with the origin at the top-left, x increasing rightward and y downward, and `0 ≤ x < width`, `0 ≤ y < height`. The station applies EXIF orientation before declaring this frame.

```sh
export PYTHONPATH=backend
python -m app.dataset export-image "$image_id"
python -m app.dataset import-labelme "$image_id" "$labelme_json"
python -m app.dataset validate annotations
```

The export is a lossless source-resolution PNG named by image ID. Annotate that PNG in a local LabelMe session using the types below as labels. The import supports points, polygons and lines. It checks the image name and dimensions and writes a separate provisional record. Review, merge and save it in the private `annotations.json` before validation. The adapter requires the exported dimensions. If a separate review tool resizes an image without crop or padding, for pixel-center coordinates record both dimensions and apply `x_source = (x_preview + 0.5) * width_source / width_preview - 0.5` and the corresponding height mapping. Record every crop/padding offset if applicable. Resolve and validate mapped geometry at source resolution. Contact sheets are overview previews.

| Subject | Types and geometry |
|---|---|
| Scene regions | `inspection_roi`, `fixture_board`, `background_exclusion`, `ambiguous_region`, `occluded_region`, `non_target_harness` as polygons or binary masks. |
| Harness foreground | `harness_foreground` as binary RLE over every decoded pixel. Traverse top-to-bottom rows, each left-to-right, starting with a background run which may be zero. Runs alternate, and lengths sum to width × height. An all-background verified mask has one run of width × height. |
| Physical objects | `physical_terminal` and `physical_junction` as points. `terminal_identity` uses a point and records the label in `class_label`. |
| Semantic branches | `branch_connectivity` links existing features with explicit visual/engineering provenance. The projected centerline paths are `terminal_to_junction_path`, `junction_to_junction_path` and `node_to_node_path` as polylines. |
| Mathematical graph | `graph_node` points and `graph_edge` links between those points. |
| Tape and stickers | `green_tape`, `dark_blue_tape`, `grey_tape` and `sticker` as polygons or masks. |

Record a stable `feature_id` within each image, geometry, visibility, state, origin, evidence source, reviewer or approval record, and notes for ambiguous or occluded regions. Examples of state are `UNANNOTATED`, `PROVISIONAL`, `VERIFIED`, `AMBIGUOUS`, `OCCLUDED` and `NOT_APPLICABLE`. An image-level coverage map is separate from each feature. Mark a type's coverage `VERIFIED` only after reviewing the full image for that type, with approval evidence in `coverage_evidence`. An empty set is usable as ground truth only with independently verified complete coverage. Provide masks through the versioned RLE record, and use explicit geometry and entity IDs for links and paths.

A geometry from an algorithm is an `ALGORITHM_PROPOSAL`. It remains unverified. An independent reviewer can produce a human annotation with review provenance and a signed approval record linked to the proposal. A skeleton endpoint can arise from a segmentation break or clip. Use physical terminal labels only for independently identified terminals. At a crossing, record the projection and uncertainty. Electrical connectivity needs supporting engineering evidence.
