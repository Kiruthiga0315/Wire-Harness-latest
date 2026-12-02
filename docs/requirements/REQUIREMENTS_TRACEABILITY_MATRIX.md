# Requirements traceability matrix

EXISTS means a current implementation produces the specified engineering output. PARTIAL means scope, calibration, completeness or evidence is missing. MISSING means no implemented mechanism was identified. Factory acceptance for all rows remains open.

| Required output | Status | Current path and gap | Acceptance evidence needed |
|---|---|---|---|
| Terminal count | PARTIAL | `HarnessGraphService.analyse` counts skeleton endpoints. Those can be splits, clipped wires or fixture artifacts. | Unit-level hand-verified physical terminal counts and confusing negatives |
| Junction count | EXISTS | Graph candidate clustering and graph metrics return a count. Crossing/merge accuracy unknown. | Factory-defined junctions, annotated crossings and merges |
| Branch count | EXISTS | Graph resolves two-node residual components and tracks unresolved components. | Annotated branches, short paths, loops and occluded cases |
| Node count | EXISTS | Node count is derivable from the engineering graph node list. The response has no dedicated node-count field. | Approved node semantics and annotated topology |
| Coordinates of all detected features | PARTIAL | Graph returns endpoint and junction coordinates, ROI colour returns a rectangle. No complete feature coverage or board coordinate mapping. | Approved coordinate frames, registration and annotations |
| Terminal-to-junction length | PARTIAL | Weighted shortest path to nearest candidate terminal per junction, plus straight distance in pixels. | Required pairs, physical endpoint definition, calibrated path and metrology comparison |
| Junction-to-junction length | PARTIAL | Branch entries can connect two junction IDs and expose lengths in pixels. No dedicated calibrated pair result. | Required pair and path semantics, measured references and uncertainty |
| Node-to-node length | PARTIAL | Resolved edges provide path/chord pixels. No general requested-pair calibrated output. | Pair semantics, disconnected/ambiguous handling and calibrated references |
| Green, dark blue and gray tape detection | PARTIAL | `ColorInspectionService.inspect` classifies a preconfigured ROI with GREEN, BLUE and GREY bins. No dark-blue class, tape localization or approved calibrated thresholds. | Approved tape samples, standardized illumination and class confusion study |
| Sticker detection | MISSING | No sticker detector or sticker evidence in the real pipeline. | Sticker classes, ROI, acceptance rules and labeled positive/negative examples |
| Terminal identification | MISSING | Graph labels endpoints with local IDs; no component identification adapter. | Approved terminal parts, view/occlusion definitions and class labels |
| Approved-reference matching | MISSING | Demo recipe and reference directory exist. Real engine lacks registered, versioned reference comparison. | Approved references and revisions, correlation with part IDs, registration acceptance |
| PASS / REJECT / REVIEW_REQUIRED | PARTIAL | Streamlit engine gives NOT_EVALUATED overall and REVIEW_REQUIRED for evidence rules. Demo PASS/NG and ROI PASS/NG have different scopes. | Signed verdict rules including invalid, uncertain and missing evidence; deterministic decision tests |
| Evidence-based reporting | PARTIAL | Streamlit exports actual evidence and explicit unavailable rules. Local reports mix demo verdicts with pixel measurements. Evidence lineage and retention are unspecified. | Versioned recipe/calibration, source and evidence IDs, reproducibility and retention requirements |

## Phase 00.1 consolidation update

The matrix above records Phase 00. Live Inspection now exposes graph measurements, nodes, proximity metrics and optional configured ROI colour on uploaded images. Reports now derives from the same completed inspection, carries filename/hash and engine provenance, and remains session-scoped. Factory outcome, physical dimensions, terminal and sticker identity, approved reference matching and retention remain open.
