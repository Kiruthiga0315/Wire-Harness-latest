# ROI verification protocol

The review domain uses the station-decoded source image with the same width, height, orientation and xy coordinate convention as the existing annotation schema. For each selected frame confirm the intended harness and identifiable target panel. Include the visible continuation up to the image boundary where supported. Mark fixture envelope, known background and non-target objects separately. Record occlusions and ambiguous wiring. Source filenames, visual similarity and station graph coordinates do not establish specimen identity or actual branch connectivity.

## Annotation and review

An annotation record distinguishes feature geometry from whole-image coverage. A reviewer records `VERIFIED` coverage only after checking each feature in that category and confirming any known absences. A verified foreground mask must be explicit, including when confirmed empty. Approximate panel outlines, selected foreground snippets, and assistant scene interpretations are provisional. A separate independent human annotation with source, reviewer and approval evidence is required for verification. Keep an outermost-band polyline for positively identified boundary wiring and record whether it appears to extend out of view.

## Scoring policy

The baseline mask is produced on the full decode by the unchanged segmentation service. The verified target ROI is applied only when scoring. A frame can be scored when independently verified coverage exists for `inspection_roi`, `harness_foreground`, `background_exclusion`, `non_target_harness`, `ambiguous_region` and `occluded_region`. Empty sets for background, non-target, ambiguity or occlusion require explicit verified coverage. Verification of an ambiguous or occluded region confirms its exclusion geometry and preserves the underlying uncertainty. Document the fixture surface and boundary wires where applicable for review.

Within the verified ROI, exclude the union of verified ambiguous and occluded pixels from every denominator. Known background and non-target objects inside the valid ROI count as negatives and can contribute false foreground. Foreground outside the ROI or in a known exclusion within the valid score area is conflicting geometry and blocks scoring. A missing annotation, incomplete coverage or empty valid ROI also returns `NOT_EVALUATED`. Included pixels feed the existing IoU, Dice, precision, recall and false foreground rate formulas. A zero denominator yields null. Scored cases include a comparison overlay and exact indexed error regions with value 1 for missed foreground, 2 for false foreground, 3 for excluded uncertainty and 0 elsewhere.

## Boundary and graph interpretation

The trace records stage inputs at the existing minimum-area filter and uses the preserved filter outputs. A diagnostic reconstruction of threshold/closing provenance must match the captured closing byte-for-byte. Pixel differences locate closing additions, minimum-area rejection and border rejection. Connected-component boxes and sizes show where each mechanism operates. A closing component linked to two or more threshold components indicates a merge in the binary image. Physical wire identity and incorrect connections require an independent source review.

Graph rings reproduce the Phase 01 endpoint and junction candidates for the same decoded input. Comparing these to visibly distinct background, fixture hardware, or wire regions helps prioritize review. Only independently verified object geometry and connectivity support accuracy claims and controlled preprocessing comparisons.
