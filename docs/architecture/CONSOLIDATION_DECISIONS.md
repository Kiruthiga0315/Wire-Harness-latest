# Consolidation decisions

| Overlap reviewed | Decision and supporting evidence |
|---|---|
| Streamlit overlaid PNG and old React demo report annotation | Keep both. The engine banner adds overall engineering status and centreline. The report annotator labels up to ten branches and manages text placement. They share the exact completed graph, so reporting never repeats segmentation. Three PNG byte comparisons cover legacy engine output; report and browser tests cover availability of the separate report image. |
| Real summary JSON/CSV and legacy report CSV | Keep the existing summary serializer, preserve legacy report formatter with the characterization router, and use the real summary CSV for station reports. The old report schema requires mock-oriented result values, so its station URL returns explicit 410. Browser JSON includes the legacy summary plus provenance and export evidence. |
| Streamlit uploader vs React preview vs file-path demo endpoints | React previews and posts original bytes. Canonical validation stays in `cloud_io.decode_uploaded_image` with byte, content type, image format, dimension, EXIF orientation and compositing checks. Existing Engineering fixture paths retain their decode and response behavior. |
| Segmentation skeleton and graph skeleton | Keep both. The segmentation skeleton is a standalone preview, while graph analysis accepts an arbitrary binary mask and derives topology and weighted edges. No algorithm thresholds, graph formulas, or output units changed. |
| Cloud configuration vs engineering defaults | Translate the five engine settings into typed request options and React controls. The single recognized engineering variant stays the default. Confidence is disabled in React because inference is unavailable; the API retains the existing configuration value. |
| ROI colour vs terminal, tape object and sticker detection | Reuse ROI colour for explicit uploaded-image regions. Keep its score and PASS/NG as local ROI evidence. Leave unsupported object identity and factory verdicts unevaluated. |
| Two visual renderers and report storage | Replace standalone presentation with existing station layout and request evidence. Use one browser-tab result without adding a persistence system. |

The [Ponytail maintainability review](https://github.com/DietrichGebert/ponytail#how-it-works) informed the choice to extend existing services after tracing callers. No external refactoring tool was installed or run.
