# Preservation matrix

## Protected pages

| Route | Source | Before and after SHA-256 |
|---|---|---|
| `/` | `frontend/src/pages/DashboardPage.tsx` | `bb1d68d3c55b95a69d979c3d1da9f307866d61a51346f4be19c8713260b43389` |
| `/cameras` | `frontend/src/pages/CamerasPage.tsx` | `02d95d0e6e557ef4ce1c61174f8c66fde8548d9e4c5febefe7589d6b14461a78` |

`/calibration` is a camera-related placeholder backed by shared `ComingSoonPage.tsx` and `App.tsx`. Its files are included in byte-preservation verification along with shared styles, components, navigation and routing. Future phases should recompute protected hashes before and after work. Any owner-authorized exception should identify the exact files and new hashes.

| Behavior to retain | Phase 00 evidence | Future acceptance check |
|---|---|---|
| All page routes and interaction layout | Original frontend source bytes preserved, clean build passes | Exercise navigation, upload/preview/reset, engineering panels and report filtering/export |
| API routes, request/response shapes, errors and persistence | Backend source/data bytes preserved, existing backend suite passes | Compatibility and SQLite restart characterization before any API or state changes |
| Segmentation outputs and exact graph measurements | Service bytes preserved, fixture and synthetic suites pass | Characterize ambiguous nodes, disconnected segments, length conventions and overlays |
| ROI colours, stats, coordinate clamp and debug evidence | Colour service bytes preserved, tested labels and ROI pass | Validate boundary cases and approved lighting/tape samples before tuning |
| Cloud truthfulness, upload validation and downloads | Streamlit and cloud service bytes preserved, root suite passes | Keep unavailable results and units explicit, exercise session reset and exports |
| Demo recipe, mock endpoint and report helpers | Existing code preserved, mock/report assertions pass | Preserve helper behavior for authorized characterization while preventing mock values from reaching a real inspection result |
| Originals and inspection history assets | Workspace snapshot match, three ZIP digest checks; analysis used in-memory copies | Keep originals read-only, record provenance and review retention before publishing |

Live Inspection, Models and Reports already expose demo or mock behavior outside the two exempt pages. This is an open requirement conflict. Resolve the authorized migration of those flows before substituting real evidence; Phase 00 preserves existing behavior.
