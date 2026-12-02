# Phase 01.1 implementation report

**Software and review artifacts COMPLETE. Dataset verification PARTIAL.** The review package is ready for independent factory review. Segmentation accuracy is `NOT_EVALUATED`. All source captures derive from the three authorized gain ZIPs.

## Selection and annotations

The deterministic purposive queue contains **34 frames**. It includes 12 from 6Gain, 12 from 7Gain and 10 from 9Gain. Selection used 24 within-gain extrema across mean luma, highlight clipping, baseline occupancy and graph node count. Six previously documented visual examples cover fixture clutter, glare, shadows, partial harnesses, multiple panels, frame edges and human obstruction. Both members of the closest pair in each of four represented gain combinations were added for relationship review. Selection reason overlaps explain the final frame count. The queue can be expanded by manifest image ID.

The private versioned ROI dataset contains 34 records. Six frames have **19 provisional features**. These comprise six candidate ROIs, six background examples, two occlusion regions, two boundary-wire polylines, one fixture outline, one ambiguous region and one short foreground example. The latter has partial coverage. All draft labels were made from the reviewed source imagery and carry assisted visual review provenance. There are **zero independently verified features, zero verified foreground masks and zero scored frames**.

The identity queue contains **486 unresolved images**, seven candidate filename groups and 27 perceptual pairs. Exact byte and decoded-pixel duplicate groups both remain zero. All 486 dataset roles are unassigned. No specimen relationship or locked split was created.

## Boundary and topology evidence

All 34 source-aligned packages include the baseline mask, stage overlay and reusable Phase 01 graph candidates. The baseline rejected 271 edge-connected components and 10,802 small components across these frames. Morphological closing produced 2,507 connected components linked to multiple pre-close threshold components, including components later rejected. These are stage counts across the purposive subset.

| Visual finding | Measured evidence in the private review crops |
|---|---|
| Visible wiring at left and right frame edges overlaps the border rejection layer | 51,003 and 16,000 pixels removed at the border stage in the two crops. No retained pixels in either crop. Counts include other scene pixels inside each crop. |
| A printed fixture label entered the foreground | 4,682 retained pixels and two endpoint and three junction candidates in the label crop. The source view shows the label independently of the algorithm overlay. |
| Shaded background rail structures entered the foreground | 122,052 retained pixels and 15 endpoint and 20 junction candidates in the rail crop. These are non-wire graph candidate locations in the source scene. |
| Fixture hardware and wire projections overlap in dense regions | The mixed close-up contains 77 endpoint and 80 junction candidates. Individual pin versus wire contributions require review. |
| Small removals and closing additions can be localized | In one mixed wiring and fixture crop, area filtering removed 5,658 pixels and closing added 6,378 pixels. The source evidence does not establish a specific thin wire lost to the area threshold or a specific pair of wires incorrectly joined. |

The private observation record links each crop, image ID and bounding box to its measurable evidence. These findings identify preprocessing risks and review priorities. They do not establish segmentation or topology error rates.

## Remaining factory review and Phase 02 readiness

Factory reviewers need to designate the inspection target, correct draft boundaries and exclusions, trace foreground at original resolution, and sign off uncertainty. The specimen and session crosswalk is still required before assigning validation or locked evaluation roles. The package supports exploratory inspection and experiment planning. Controlled, scored Phase 02 comparisons remain pending independent masks and identity review. Phase 02 implementation has not begun.

## Files changed in Phase 01.1

- `backend/app/dataset/__main__.py`
- `backend/app/dataset/annotation_io.py`
- `backend/app/dataset/mask_review.py`
- `backend/app/dataset/metrics.py`
- `backend/app/dataset/records.py`
- `backend/app/dataset/review_selection.py`
- `tests/test_phase01_1_review.py`
- `docs/dataset/GROUND_TRUTH_REVIEW_WORKFLOW.md`
- `docs/dataset/ROI_VERIFICATION_PROTOCOL.md`
- `docs/implementation/PHASE_01_REPORT.md`
- `docs/implementation/PHASE_01_1_REPORT.md`
- `docs/implementation/PHASE_01_1_TEST_RESULTS.md`

[Review workflow](../dataset/GROUND_TRUTH_REVIEW_WORKFLOW.md) · [ROI verification protocol](../dataset/ROI_VERIFICATION_PROTOCOL.md) · [Test results](PHASE_01_1_TEST_RESULTS.md)
