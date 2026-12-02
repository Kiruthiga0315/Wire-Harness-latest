# Image quality metrics

The measurements operate on each successful station decode at full resolution. The decoder returns 8-bit BGR, applies EXIF orientation and composites PNG transparency on white. OpenCV converts BGR to gamma-encoded grayscale using its BT.601 coefficients, approximately `Y' = 0.114B' + 0.587G' + 0.299R'`, quantized to 0–255. This luma is a digital signal, with no photometric or radiometric calibration.

| Metric | Definition and scale | Interpretation and limits |
|---|---|---|
| Mean, median and standard deviation | Mean, population standard deviation and first grayscale bin reaching 50% cumulative pixels. Digital code values. | Exposure, scene content, board area and framing contribute to these values. |
| Dynamic range and contrast | First grayscale bins reaching 5% and 95% cumulative pixels. Report `P95 − P05` in code values and `(P95 − P05)/(P95 + P05)` as a dimensionless contrast measure. Return null for zero denominator. | Describes the spread of rendered intensities. |
| Dark and bright fractions | Proportion of pixels with `Y' ≤ 15` and `Y' ≥ 240`, respectively. | Descriptive signal categories. Glare and bright board material can contribute to the bright tail. |
| Clipping and channel saturation | Proportion with `Y' = 0`, `Y' = 255`, and at least one BGR channel equal to 255. | Decoded endpoint codes are clipping indicators. The amount of raw sensor clipping remains unknown. |
| Focus indicator | Population variance of OpenCV's signed 32-bit Laplacian with `ksize=1`, default reflected boundary. Squared code-value scale. | Sensitive to small-scale edges, JPEG artifacts, wire density, framing and blur. |
| Edge density | Nonzero Canny edge pixels divided by image area. Thresholds 50 and 150, default 3-pixel aperture and L1 gradient. | Responds to labels, fixture features, wires, texture, and contrast. |
| Local illumination variation | Population standard deviation of means of an 8 × 8 grid of image tiles, weighting tiles equally. Digital code values. | Includes scene coverage and dark floor/background as well as illumination variation. |
| Color distributions | Per-channel mean, population standard deviation and 16 equal-width bins of 16 code values. Grayscale histogram uses the same bins. | Device-dependent encoded values. No white balance or color calibration is inferred. |
| Noise indicator | Mean absolute residual from a 3 × 3 median-filtered grayscale image. Code values. | Wires, JPEG compression and scene texture influence the residual. A blank target or controlled flat field is needed to estimate sensor noise. |

Gain summaries give image counts and each metric's minimum, 5th percentile, median, 95th percentile, maximum and mean across images. The plot uses shared 16-bin edges across gains for each plotted statistic, with bar heights normalized to each gain's image count. Contact sheets use up to 24 previews per group spread through member order. They are for scene review. Use the source-resolution export for annotation.

The default review queue uses within-gain tails. It marks image values strictly below the 5th percentile of Laplacian variance or strictly above the 95th percentile of bright fraction, dark fraction or median-filter residual. Change the fraction with `scan --review-tail-fraction FRACTION`, or use zero to disable. These are provisional review cues. Every capture remains in the manifest.

## Similarity

Byte identity uses SHA-256. Pixel identity uses SHA-256 of the exact station-decoded array plus a dimension/encoding prefix. The perceptual screen resizes grayscale to 17 × 16 using OpenCV area interpolation, sets each of the 256 bits when a sample exceeds its immediate left neighbor, and counts differing bits. The default distance ceiling is 20 via `scan --similarity-distance`; the output also reports the historical ceiling of 5. It reports how many pairs qualify and retains the union of the three nearest qualifying non-pixel-identical neighbors per image. Each pair is a review group. Fixture layout, framing and repeated acquisition can produce a close match. Confirm physical identity through the [specimen identity protocol](SPECIMEN_IDENTITY_PROTOCOL.md).
