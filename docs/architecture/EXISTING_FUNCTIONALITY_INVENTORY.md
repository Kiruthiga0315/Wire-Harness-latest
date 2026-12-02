# Existing functionality inventory

Coverage is mapped to assertions in the existing pytest suites. Partial coverage protects the listed case only. **UNPROTECTED** identifies behavior without a direct assertion found in those suites. Paths in the service table are relative to `backend/app/services`.

| File and function | Input → output and callers | Dependencies, behavior and preservation cases | Coverage |
|---|---|---|---|
| `cloud_io.py:decode_uploaded_image` | Bytes, filename and MIME → decoded BGR for Streamlit `main` | Pillow verifies image format and bounds, handles orientation and channel conversion. Preserve safety checks for mismatched, unsupported, corrupt and oversized input. Demo image loading uses a separate filename-based OpenCV path. | `tests/test_cloud_io.py` verifies format, bounds, corruption and BGR; orientation behavior UNPROTECTED |
| `harness_segmentation_service.py:segment_file`, `segment` | Path or BGR → mask, contours, skeleton, dimensions and metrics for engineering, graph, reports and cloud | OpenCV grayscale and 5×5 Gaussian blur, inverted Otsu, elliptical closing, area filter and border rejection, external contours; scikit-image thinning. Dark-on-light assumption. Preserve evidence arrays separately, and decode error. | `backend/tests/test_segmentation.py`, cloud engine tests; standalone decode failure UNPROTECTED |
| `harness_segmentation_service.py:_remove_small_components`, `_remove_border_components` | Binary mask → cleaned mask and removed counts; `segment` | 8-connected labels, area floor max(64, configured fraction of frame); removes any foreground label touching a frame edge. A real clipped harness may be dropped. | Synthetic segmentation test asserts small-component removal and border rejection. Exact cutoff boundaries UNPROTECTED |
| `harness_graph_service.py:analyse`, `_points_from_mask`, `_cluster_junction_candidates` | Nonempty 2D mask, optional image → candidate points, graph and overlay for engineering, reports and cloud | Re-skeletonizes the mask (separate from segmentation preview); counts 8-neighbors via convolution, endpoints degree 1 and junction pixels degree >2. Clusters near junctions spatially. All-zero mask yields empty evidence. Crossing or fixture can resemble a junction. | `backend/tests/test_harness_graph.py` exercises T and demo API; crossings, empty foreground and nearby independent junctions UNPROTECTED |
| `harness_graph_service.py:_measure_topology`, `_nearest_distance`, `_point_distance`, `_orientation`, `_skeleton_length` | Skeleton and node regions → resolved branches, node degree, orientation and unresolved count; `analyse` | Residual connected segments must touch exactly two labels. Length counts orthogonal/diagonal pixel-pair weights plus endpoint offsets for branches. Euclidean chord and angle are separate outputs. Loops, touching nodes and ambiguous segments need characterization. Preserve total and extracted subtotals independently. | T and demo graph assertions; loops, ambiguous connectivity and physical accuracy UNPROTECTED |
| `harness_graph_service.py:_nearest_terminal_distances`, `_dijkstra_nearest_terminal`, `_branch_pair_distances` | Weighted adjacency and coordinates → nearest reachable endpoint per junction; per-junction incident branch pairs | Heap-based shortest path; no row for unreachable endpoints. Pair outputs are half combined path, rounded chord-midpoint Euclidean distance and wrapped angle. These are distinct from all-pairs node lengths. | Graph and cloud tests exercise output; disconnected, tied and multi-hop cases UNPROTECTED |
| `harness_graph_service.py:_draw_overlay` | Skeleton, points and optional base image → annotated evidence; graph consumers | OpenCV overlay with candidate markers; visual diagnostic separate from report/cloud banners. | Image output exercised; precise visual rendering UNPROTECTED |
| `color_inspection_service.py:normalize_expected_colour`, `extract_roi` | Expected label and image coordinates → canonical label and copied ROI; `inspect` | GRAY → GREY; rejects unsupported labels, bad shape/size/outside ROI. Left/top clamp shifts the rectangle inward before right/bottom clipping. | Colour API confirms configured ROI; invalid ROIs and alias edge cases UNPROTECTED |
| `color_inspection_service.py:inspect`, `_classify_pixels`, `_estimate_dominant_colour` | ROI and expected colour → detected colour, mean HSV/Lab, confidence, PASS/NG and ROI | OpenCV HSV bins, Lab summaries, chromatic foreground preference, black fallback and histogram dominance. Confidence is heuristic. Purple/magenta maps to red; blue is broad and can become black at low V. No tape object localization. | `backend/tests/test_color_inspection.py` covers eight color classes, board dominance and checkpoint API/debug |
| `inspection_engine.py:inspect_harness` (method and module function), `available_variants`, `model_status`, `_discover_model_status` | BGR, variant and config → `InspectionResult`; Streamlit calls method, module function convenience wrapper | Reuses mask and graph, preserves candidate counts and pixel measurements, no detections when adapter absent. Missing weights and unsupported file are distinguishable. Model confidence setting does not enable an inference path. | `tests/test_inspection_engine.py` covers real evidence, missing/unsupported inference, fixture immutability and repeated calls; wrapper UNPROTECTED |
| `inspection_engine.py:_validate_image`, `_validate_config`, `_rule_results`, `_annotate_result` | Image/config/graph → checks, per-rule evidence and annotated raster | uint8 3-channel minimum 16×16, declared parameter ranges; segmentation and topology REVIEW_REQUIRED, unavailable production checks NOT_EVALUATED and overall NOT_EVALUATED. Overlay generated on a copy. | Engine tests cover invalid inputs, honest status, annotations; complete config boundary matrix UNPROTECTED |
| `inspection_engine.py:InspectionResult.to_summary_dict`; `cloud_io.py:encode_annotated_png`, `inspection_json_bytes`, `inspection_csv_bytes` | Result → structured summary and download bytes for Streamlit | Preserves evidence, measurement units, config, warnings and rule results; image encoding distinct from JSON/CSV. | Export parsing in `tests/test_cloud_io.py`; exact CSV field compatibility UNPROTECTED |
| `mock_inspection_service.py:evaluate` | Model, checkpoint list and cycle time → hardcoded checkpoint observations and PASS/NG; Live API and Reports | Three explicit NG scenarios, expected-value echo otherwise, ROI boxes from recipe, deterministic counts. No image input. This overlaps reporting verdict shape only and must stay out of production evidence. | `backend/tests/test_mock_inspection.py`; seeded 9 PASS and 3 NG, mock API |
| `reporting_service.py:generate`, `_annotate_measurements`, `_draw_branch_label` | Recipe and BGR → timestamped report with mock checkpoint results plus real pixel graph and annotation | Compose existing services; separate report banner and top-ten length label placement, collision avoidance. IDs have second resolution. API CSV and JSON independently regenerate. | `backend/tests/test_reports.py`; collision handling and ID uniqueness UNPROTECTED |
| `checkpoint_service.py:list_for_model`, `create`, `update`, `delete`, `_require_model`, `_require_checkpoint`, `_next_checkpoint_id` | Session, model ID, checkpoint payload → scoped rows or errors; checkpoint routes | SQLAlchemy persistence, model scoping, duplicate check and generated ENG IDs. Preserve partial updates, identifiers and route error contracts. Allocation under concurrency is UNPROTECTED. | `backend/tests/test_checkpoints.py`, CRUD and scoping |

## Entry points and supporting functions

| File and symbols | Inputs, outputs, callers and behavior | Coverage |
|---|---|---|
| `backend/app/api/routes/images.py` `resolve_demo_image`, `get_demo_image` | Demo fixture lookup recognizes the bundled double extension; returns original JPEG bytes or 404. Engineering and report routes share lookup. | `backend/tests/test_health.py` covers served JPEG; missing asset UNPROTECTED |
| `backend/app/api/routes/engineering.py` `segment_demo_image`, `analyse_demo_harness_graph`, `inspect_checkpoint_colour`, `_png_data_url` | Demo path or checkpoint request → JSON DTO with metrics/coordinates and renderable preview; reports have an overlapping PNG helper. Missing or unreadable fixtures and invalid colour config return errors. | Segmentation, graph and colour API tests; error-path matrix UNPROTECTED |
| `backend/app/api/routes/reports.py` `_generate_demo_report`, `_png_data_url`, `get_demo_report`, `export_demo_report_csv` | DB and fixture → JSON with annotated image or CSV with summary, checkpoint and branch sections; Reports calls both. Distinct from Streamlit exports. | Report tests for both formats |
| `backend/app/api/routes/inspections.py` `process_demo_inspection` | Model ID → enabled CP-prefixed rows, simulated delay and mock response; 404 model and 422 empty recipe. | Mock API happy path; missing/empty recipes UNPROTECTED |
| `backend/app/api/routes/checkpoints.py` `list_checkpoints`, `create_checkpoint`, `update_checkpoint`, `delete_checkpoint` | Pydantic payload and SQLAlchemy session → scoped checkpoint CRUD and HTTP status mapping. Engineering editor consumes endpoints. | CRUD test; runtime concurrency UNPROTECTED |
| `backend/app/main.py` `lifespan`, `root`; `backend/app/api/routes/health.py` `health_check` | Settings and DB probe → startup/seed and service status; front end polls health, configuration includes CORS. | Health and lifespan indirectly exercised; unavailable DB and CORS combinations UNPROTECTED |
| `backend/app/core/database.py` `get_db`, `check_database_connection`, `initialize_database`, `seed_demo_data`, `_enable_sqlite_foreign_keys` | SQLAlchemy engine/session, schema initialization, startup CP recipe insert/reset and SQLite FK/optimize. Existing CP rows are reset and missing CP rows recreated; ENG rows survive. | Seeded recipe and CRUD exercised; restart persistence and PostgreSQL UNPROTECTED |
| `backend/app/core/settings.py` `get_settings`, `_project_root`, `_database_url`, `_storage_path`, `Settings.ensure_directories`, `allowed_origins`, `project_root`; `core/logging_config.py:configure_logging` | Env/project path → cached config, local storage directories and logging. `backend/app/config.py` preserves import compatibility. | Indirect app startup only; environment/path override semantics UNPROTECTED |
| `streamlit_app.py` `main`, `load_inspection_engine`, `_inject_style`, `_render_result`, `_result_table_rows`, `_measurement_rows`, `_branch_rows`, `_junction_rows`, `_terminal_distance_rows`, `_branch_pair_rows` | Upload and configuration widgets → cached engine and per-session result, styled tabs, evidence and downloads. Changed upload invalidates previous result. | `tests/test_streamlit_startup.py` covers startup and responsive style; interactive upload/reset/export workflow UNPROTECTED |
| `run.py` `resolve_backend_python`, `resolve_npm`, `validate_setup`, `run_application`, `stop_process`, `main` | Local host/VENV/npm resolution → checks and subprocess lifecycle. Prefers Windows Python when that file exists, which is incompatible with macOS. | UNPROTECTED |
| `frontend/src/services/api.ts` and `hooks/useSystemHealth.ts` | Fetch adapters and health state connect the React pages to routes in the call graph; maps HTTP/network errors, handles demo blob and CSV download. | Browser behavior UNPROTECTED |
| `frontend/src/App.tsx`, `layouts/AppShell.tsx`, `pages/*.tsx`, `components/*.tsx` | React routes, layout and transient state. Engineering checkpoint editor consumes CRUD; graph and color panels request evidence; live board draws selected mock bounding boxes. Reports filters and downloads. | React route, navigation, upload preview, state, visual rendering and accessibility UNPROTECTED |

## Directory and source index

All observed directories are represented below. Bundled dependency and generated-cache internals are grouped by root.

```text
.pytest_cache/ (bundled or generated subtree)
.streamlit/
  config.toml
__pycache__/ (bundled or generated subtree)
backend/
  .pytest_cache/ (bundled or generated subtree)
  .venv/ (bundled or generated subtree)
  app/
    __pycache__/ (bundled or generated subtree)
    api/
      __pycache__/ (bundled or generated subtree)
      routes/
        __pycache__/ (bundled or generated subtree)
        __init__.py
        checkpoints.py
        engineering.py
        health.py
        images.py
        inspections.py
        reports.py
      __init__.py
      router.py
    core/
      __pycache__/ (bundled or generated subtree)
      __init__.py
      database.py
      logging_config.py
      settings.py
    models/
      __pycache__/ (bundled or generated subtree)
      __init__.py
      checkpoint.py
      product_model.py
    schemas/
      __pycache__/ (bundled or generated subtree)
      __init__.py
      checkpoint.py
      color_inspection.py
      harness_graph.py
      inspection.py
      report.py
      segmentation.py
    services/
      __pycache__/ (bundled or generated subtree)
      __init__.py
      checkpoint_service.py
      cloud_io.py
      color_inspection_service.py
      harness_graph_service.py
      harness_segmentation_service.py
      inspection_engine.py
      mock_inspection_service.py
      reporting_service.py
    __init__.py
    config.py
    main.py
  tests/
    __pycache__/ (bundled or generated subtree)
    test_checkpoints.py
    test_color_inspection.py
    test_harness_graph.py
    test_health.py
    test_mock_inspection.py
    test_reports.py
    test_segmentation.py
  requirements-dev.txt
  requirements.txt
data/
  calibration/
    .gitkeep
  captured_images/
    .gitkeep
  inspection_results/
    graph_feasibility/
      graph_overlay.png
      skeleton.png
    segmentation_feasibility/
      binary_mask.png
      contours.png
      skeleton.png
    .gitkeep
    color_cp008_roi.png
    roi_360_465.png
    roi_365_440.png
    roi_370_450.png
    roi_375_420.png
    roi_380_455.png
  models/
    .gitkeep
  reference_images/
    .gitkeep
  reports/
    .gitkeep
  test_images/
    harness_sample_01.jpeg.jpeg
  inspection.db
docs/
  architecture.md
  cloud-readiness-audit.md
  cloud-verification-report.md
frontend/
  dist/
    assets/
      index-BtNgteSQ.js
      index-CSfAR7Dl.css
    index.html
  node_modules/ (bundled or generated subtree)
  src/
    components/
      ColorInspectionPanel.tsx
      EngineeringCheckpointEditor.tsx
      HarnessBoard.tsx
      HarnessGraphPanel.tsx
      MetricCard.tsx
      PageHeader.tsx
      StatusPill.tsx
    hooks/
      useSystemHealth.ts
    layouts/
      AppShell.tsx
    pages/
      CamerasPage.tsx
      ComingSoonPage.tsx
      DashboardPage.tsx
      EngineeringViewPage.tsx
      LiveInspectionPage.tsx
      ModelsPage.tsx
      ReportsPage.tsx
    services/
      api.ts
    types/
      checkpoint.ts
      colorInspection.ts
      engineering.ts
      inspection.ts
      report.ts
      system.ts
    App.tsx
    main.tsx
    styles.css
    vite-env.d.ts
  index.html
  package-lock.json
  package.json
  tsconfig.app.json
  tsconfig.json
  tsconfig.node.json
  vite.config.ts
logs/
  .gitkeep
  application.log
tests/
  __pycache__/ (bundled or generated subtree)
  conftest.py
  test_cloud_io.py
  test_inspection_engine.py
  test_streamlit_startup.py
.env.example
.gitignore
AI Wire Harness Inspection.lnk
DEPLOYMENT.md
README.md
docker-compose.yml
requirements-dev.txt
requirements.txt
run.cmd
run.py
run_streamlit.cmd
streamlit_app.py
```

## Python symbol index

Definitions are listed with baseline line numbers.

- `backend/app/api/routes/checkpoints.py` — `list_checkpoints:17`, `create_checkpoint:25`, `update_checkpoint:39`, `delete_checkpoint:52`

- `backend/app/api/routes/engineering.py` — `_png_data_url:46`, `segment_demo_image:59`, `inspect_checkpoint_colour:102`, `analyse_demo_harness_graph:176`

- `backend/app/api/routes/health.py` — `HealthResponse:12`, `health_check:24`

- `backend/app/api/routes/images.py` — `resolve_demo_image:17`, `get_demo_image:31`

- `backend/app/api/routes/inspections.py` — `process_demo_inspection:24`

- `backend/app/api/routes/reports.py` — `_png_data_url:25`, `_generate_demo_report:33`, `get_demo_report:69`, `export_demo_report_csv:113`

- `backend/app/core/database.py` — `Base:11`, `_enable_sqlite_foreign_keys:28`, `get_db:34`, `check_database_connection:42`, `initialize_database:51`, `seed_demo_data:64`

- `backend/app/core/logging_config.py` — `configure_logging:8`

- `backend/app/core/settings.py` — `_project_root:11`, `_database_url:18`, `_storage_path:34`, `Settings:42`, `Settings.allowed_origins:57`, `Settings.project_root:61`, `Settings.ensure_directories:64`, `get_settings:78`

- `backend/app/main.py` — `lifespan:21`, `root:53`

- `backend/app/models/checkpoint.py` — `Checkpoint:15`

- `backend/app/models/product_model.py` — `ProductModel:15`

- `backend/app/schemas/checkpoint.py` — `CheckpointFields:6`, `CheckpointCreate:19`, `CheckpointUpdate:23`, `CheckpointRead:36`

- `backend/app/schemas/color_inspection.py` — `ColorInspectionRequest:6`, `ColourVector:12`, `ROIInformation:18`, `ColorInspectionResponse:25`

- `backend/app/schemas/harness_graph.py` — `GraphPointResponse:4`, `HarnessGraphImages:9`, `HarnessGraphMetrics:14`, `BranchOrientationResponse:28`, `GraphNodeResponse:33`, `GraphBranchResponse:42`, `JunctionTerminalDistanceResponse:51`, `BranchPairDistanceResponse:58`, `HarnessGraphMeasurements:67`, `HarnessGraphResponse:77`

- `backend/app/schemas/inspection.py` — `MockInspectionRequest:7`, `InspectionBoundingBox:11`, `MockCheckpointResult:18`, `MockInspectionResponse:33`

- `backend/app/schemas/report.py` — `ReportBranchMeasurement:9`, `InspectionReportResponse:18`

- `backend/app/schemas/segmentation.py` — `SegmentationImages:4`, `SegmentationMetrics:10`, `SegmentationResponse:20`

- `backend/app/services/checkpoint_service.py` — `ModelNotFoundError:11`, `CheckpointNotFoundError:15`, `DuplicateCheckpointError:19`, `CheckpointService:23`, `CheckpointService.__init__:24`, `CheckpointService.list_for_model:27`, `CheckpointService.create:36`, `CheckpointService.update:53`, `CheckpointService.delete:61`, `CheckpointService._require_model:66`, `CheckpointService._require_checkpoint:72`, `CheckpointService._next_checkpoint_id:82`

- `backend/app/services/cloud_io.py` — `UploadedImageValidationError:23`, `decode_uploaded_image:27`, `encode_annotated_png:95`, `inspection_json_bytes:102`, `inspection_csv_bytes:110`

- `backend/app/services/color_inspection_service.py` — `ExtractedROI:36`, `ColorInspectionResult:45`, `ColorInspectionService:55`, `ColorInspectionService.normalize_expected_colour:62`, `ColorInspectionService.extract_roi:73`, `ColorInspectionService.inspect:103`, `ColorInspectionService._classify_pixels:143`, `ColorInspectionService._estimate_dominant_colour:164`

- `backend/app/services/harness_graph_service.py` — `GraphPoint:16`, `BranchOrientation:22`, `GraphNode:28`, `GraphBranch:37`, `JunctionTerminalDistance:47`, `BranchPairDistance:55`, `HarnessGraphResult:65`, `HarnessGraphService:81`, `HarnessGraphService.__init__:89`, `HarnessGraphService.analyse:94`, `HarnessGraphService._points_from_mask:155`, `HarnessGraphService._cluster_junction_candidates:159`, `HarnessGraphService._measure_topology:188`, `HarnessGraphService._nearest_distance:288`, `HarnessGraphService._point_distance:297`, `HarnessGraphService._orientation:301`, `HarnessGraphService._nearest_terminal_distances:304`, `HarnessGraphService._dijkstra_nearest_terminal:333`, `HarnessGraphService._branch_pair_distances:353`, `HarnessGraphService._skeleton_length:388`, `HarnessGraphService._draw_overlay:398`

- `backend/app/services/harness_segmentation_service.py` — `HarnessSegmentationResult:15`, `HarnessSegmentationService:28`, `HarnessSegmentationService.__init__:37`, `HarnessSegmentationService.segment_file:52`, `HarnessSegmentationService.segment:58`, `HarnessSegmentationService._remove_small_components:115`, `HarnessSegmentationService._remove_border_components:134`

- `backend/app/services/inspection_engine.py` — `InspectionInputError:23`, `ModelStatus:28`, `ObjectDetection:38`, `RuleResult:45`, `MeasurementValue:55`, `BranchMeasurement:64`, `JunctionMeasurement:74`, `JunctionTerminalMeasurement:83`, `BranchPairMeasurement:91`, `InspectionResult:101`, `InspectionResult.to_summary_dict:123`, `InspectionEngine:225`, `InspectionEngine.__init__:232`, `InspectionEngine.available_variants:237`, `InspectionEngine.model_status:241`, `InspectionEngine.inspect_harness:244`, `InspectionEngine._discover_model_status:384`, `InspectionEngine._validate_image:424`, `InspectionEngine._validate_config:435`, `InspectionEngine._rule_results:460`, `InspectionEngine._annotate_result:487`, `inspect_harness:503`

- `backend/app/services/mock_inspection_service.py` — `MockInspectionService:13`, `MockInspectionService.evaluate:22`

- `backend/app/services/reporting_service.py` — `InspectionReportResult:21`, `ReportingService:29`, `ReportingService.__init__:32`, `ReportingService.generate:37`, `ReportingService._annotate_measurements:56`, `ReportingService._draw_branch_label:123`

- `backend/tests/test_checkpoints.py` — `test_checkpoint_crud_is_scoped_to_demo_model:14`, `test_checkpoint_crud_is_scoped_to_demo_model.override_get_db:32`, `test_checkpoint_crud_is_scoped_to_demo_model.exercise_crud:38`

- `backend/tests/test_color_inspection.py` — `test_supported_colour_classification:30`, `test_foreground_colour_is_not_overwhelmed_by_board_background:48`, `test_colour_api_uses_configured_checkpoint_roi_and_optional_debug_image:66`, `test_colour_api_uses_configured_checkpoint_roi_and_optional_debug_image.override_get_db:77`, `test_colour_api_uses_configured_checkpoint_roi_and_optional_debug_image.request_colour:83`

- `backend/tests/test_harness_graph.py` — `test_t_shape_has_three_endpoints_and_one_clustered_junction:11`, `test_graph_api_returns_candidate_coordinates_and_images:44`, `test_graph_api_returns_candidate_coordinates_and_images.request_graph:45`

- `backend/tests/test_health.py` — `test_health_endpoint:8`, `test_health_endpoint.request_health:9`, `test_demo_image_endpoint_preserves_jpeg_content:23`, `test_demo_image_endpoint_preserves_jpeg_content.request_demo_image:24`

- `backend/tests/test_mock_inspection.py` — `make_demo_database:16`, `test_seeded_demo_recipe_returns_nine_pass_and_three_ng:29`, `test_mock_inspection_api_returns_deterministic_result:64`, `test_mock_inspection_api_returns_deterministic_result.override_get_db:67`, `test_mock_inspection_api_returns_deterministic_result.request_inspection:74`

- `backend/tests/test_reports.py` — `make_demo_database:13`, `test_demo_report_contains_checkpoint_and_length_evidence:26`, `test_demo_report_contains_checkpoint_and_length_evidence.override_get_db:29`, `test_demo_report_contains_checkpoint_and_length_evidence.request_report:35`, `test_demo_report_csv_contains_summary_checkpoints_and_branches:56`, `test_demo_report_csv_contains_summary_checkpoints_and_branches.override_get_db:59`, `test_demo_report_csv_contains_summary_checkpoints_and_branches.request_csv:65`

- `backend/tests/test_segmentation.py` — `test_segmentation_service_generates_requested_outputs:11`, `test_demo_segmentation_api_returns_renderable_images:33`, `test_demo_segmentation_api_returns_renderable_images.request_segmentation:34`

- `run.py` — `resolve_backend_python:18`, `resolve_npm:28`, `validate_setup:35`, `stop_process:76`, `run_application:90`, `main:144`

- `streamlit_app.py` — `load_inspection_engine:38`, `_inject_style:43`, `_result_table_rows:80`, `_measurement_rows:93`, `_branch_rows:105`, `_junction_rows:118`, `_terminal_distance_rows:133`, `_branch_pair_rows:145`, `_render_result:160`, `main:249`

- `tests/test_cloud_io.py` — `_image_bytes:21`, `test_valid_upload_decodes_to_bgr:34`, `test_unsupported_extension_is_rejected:44`, `test_mismatched_or_corrupt_upload_is_rejected:51`, `test_upload_bounds_are_enforced:62`, `test_png_json_and_csv_downloads_are_valid:80`

- `tests/test_inspection_engine.py` — `_synthetic_harness:13`, `test_real_opencv_pipeline_returns_truthful_engineering_result:21`, `test_model_file_without_validated_adapter_stays_disabled:62`, `test_invalid_inputs_and_configuration_are_rejected:75`, `test_repeated_inspections_are_independent_and_memory_safe:85`, `test_existing_harness_fixture_produces_real_annotations_without_modification:96`

- `tests/test_streamlit_startup.py` — `test_streamlit_application_starts_without_exception:11`, `test_mobile_responsive_style_is_present:19`
