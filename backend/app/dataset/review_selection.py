"""Deterministic review selection from measured Phase 01 evidence."""
from collections import defaultdict
from pathlib import Path
import json

from .ingest import PROJECT, digest_file
from .records import Identity, validated_records


def read_benchmark(directory, manifest):
    with (directory / "benchmark-summary.json").open() as stream:
        provenance = json.load(stream)
    for name in ("inspection_engine.py", "harness_segmentation_service.py", "harness_graph_service.py", "cloud_io.py"):
        if provenance["source_hashes"].get(name) != digest_file(PROJECT / "backend/app/services" / name):
            raise ValueError("Phase 01 benchmark service hashes differ from the current baseline")
    records = {}
    with (directory / "benchmark.jsonl").open() as stream:
        for line in stream:
            row = json.loads(line)
            key = row["image_id"]
            if key in records:
                raise ValueError("Duplicate Phase 01 benchmark record")
            records[key] = {field: row.get(field) for field in
                            ("sha256", "processing_status", "occupancy_percent", "nodes", "coordinate_evidence")}
    if (set(records) != {r["image_id"] for r in manifest["images"]}
            or any(records[r["image_id"]]["sha256"] != r["sha256"] for r in manifest["images"])):
        raise ValueError("Phase 01 benchmark does not match manifest captures")
    return provenance, records


def select_images(manifest, quality, benchmark, scene, similarity, additional=()):
    frames = {row["image_id"]: row for row in manifest["images"] if row["decode_status"] == "DECODED"}
    measured = {row["image_id"]: row for row in quality["records"]}
    gain_groups = defaultdict(list)
    for key, frame in sorted(frames.items()):
        if key in measured and benchmark[key]["processing_status"] == "PROCESSED":
            gain_groups[frame["gain_group"]].append(key)
    reasons = defaultdict(list)
    for group in gain_groups.values():
        for metric in ("mean_luma", "highlight_clip_fraction", "occupancy_percent", "nodes"):
            provider = measured if metric in ("mean_luma", "highlight_clip_fraction") else benchmark
            ordered = sorted(group, key=lambda key: (provider[key][metric], key))
            for tail, key in (("low", ordered[0]), ("high", ordered[-1])):
                reasons[key].append({"reason": "GAIN_METRIC_EXTREME", "metric": metric, "tail": tail,
                                     "value": provider[key][metric]})
    for item in scene["condition_evidence_examples"]:
        key = item["image_id"]
        if key not in frames:
            raise ValueError("Scene review references an unknown decoded frame")
        reasons[key].append({"reason": "PHASE_01_VISUAL_REVIEW", "observed": item["observed"],
                             "verification": item["state"]})
    closest = {}
    for pair in sorted(similarity["candidates"], key=lambda row: (row["distance"], row["image_ids"])):
        left, right = pair["image_ids"]
        if left not in frames or right not in frames:
            raise ValueError("Similarity evidence references an unknown decoded frame")
        gains = tuple(sorted((frames[left]["gain_group"] or "", frames[right]["gain_group"] or "")))
        closest.setdefault(gains, pair)
    for pair in closest.values():
        for key in pair["image_ids"]:
            other = next(k for k in pair["image_ids"] if k != key)
            reasons[key].append({"reason": "CLOSEST_PAIR_FOR_GAIN_COMBINATION", "related_image_id": other,
                                 "distance": pair["distance"], "verification": pair["verification"]})
    for key in sorted(set(additional)):
        if key not in frames:
            raise ValueError("An added review image is absent or undecoded")
        reasons[key].append({"reason": "REVIEWER_REQUESTED"})
    return {"schema_version": 1, "purpose": "PURPOSIVE_REVIEW", "records": [
        {"image_id": key, "gain_group": frames[key]["gain_group"], "reasons": reasons[key]}
        for key in sorted(reasons)
    ]}


def identity_queue(manifest, identities, similarity, split):
    ids = validated_records(identities, Identity)
    frames = {row["image_id"]: row for row in manifest["images"]}
    if {item.image_id for item in ids} != frames.keys():
        raise ValueError("Identity review requires records matching the manifest")
    sessions = defaultdict(list)
    for row in ids:
        if row.candidate_filename_session:
            sessions[row.candidate_filename_session].append(row.image_id)
    roles = {item["image_id"]: item["role"] for item in split["assignments"]}
    return {
        "schema_version": 1, "purpose": "IDENTITY_REVIEW",
        "verified_identities": sum(item.verification == "VERIFIED" for item in ids),
        "unresolved": [{"image_id": item.image_id, "gain_group": frames[item.image_id]["gain_group"],
                        "verification": item.verification, "dataset_role": roles[item.image_id]}
                       for item in ids if item.verification != "VERIFIED"],
        "candidate_filename_sessions": [
            {"session_key": key, "image_ids": sorted(image_ids),
             "evidence": "PRIVATE_ARCHIVE_FILENAME_PATTERN", "status": "UNVERIFIED_RELATIONSHIP"}
            for key, image_ids in sorted(sessions.items())
        ],
        "duplicate_groups": {key: similarity[key] for key in ("byte_identical", "pixel_identical")},
        "similarity_method": similarity["method"], "similarity_maximum_distance": similarity["maximum_distance"],
        "perceptual_pairs": similarity["candidates"],
    }
