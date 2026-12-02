# Specimen and capture identity protocol

`identities.json` is keyed by the manifest image ID. Its versioned records include physical specimen, part number, product variant, drawing revision, fixture board, camera, capture session, archive gain label, available embedded capture timestamp, approved reference ID, verification state and evidence. Unknown values are null. Keep identifiers and crosswalks in the private output location.

1. Inspect the appropriate private review queues and compare them with authorized camera export logs, station or fixture records, and traceable manufacturing specimen records.
2. Keep a filename-based session association in `candidate_filename_session` with `CANDIDATE` evidence. Repeated layouts or sequence numbers can guide the review. A filename can carry a camera identifier and a time-like token without verifying the camera, timestamp or physical specimen.
3. To mark an association verified, record its independent source, reviewer and approval record. Fill the verified specimen ID or independently establish the capture session and confirm its scope, including whether it contains any specimen seen in another session. The CLI requires `session_scope_verified` for a session used without a specimen ID.
4. Keep unresolved frames unassigned. If review confirms extra related frames, record a private `reviewed-related-groups.json` envelope with each group's `image_ids` and signed `evidence`. Review exact duplicates and candidate similarities as evidence items. Do not infer physical identity from matching bytes alone.
5. If confirming paired gain captures, independently establish the same specimen and relevant acquisition conditions including exposure, camera placement, fixture, lens and illumination. Record the evidence before performing any paired gain comparison.

The identity protocol concerns the physical source. Graph labels, foreground occupancy and nominal gain names cannot verify it.
