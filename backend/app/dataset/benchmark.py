"""Stream characterization evidence through the signed-off engine."""
from collections import deque
from concurrent.futures import ProcessPoolExecutor
from contextlib import nullcontext
from dataclasses import asdict
from hashlib import sha256
import json
import platform
from pathlib import Path
import shutil
import subprocess
import sys
from zipfile import BadZipFile

import cv2
import numpy as np
import PIL
import skimage

from app.services.cloud_io import decode_uploaded_image
from app.services.inspection_engine import ENGINE_VERSION, InspectionEngine
from .ingest import PROJECT, grouped_summary, open_source, private_output, write_json


METRICS = ("occupancy_percent", "endpoints", "junctions", "branches", "nodes",
           "unresolved_segments", "centreline_px", "runtime_ms")


def benchmark_row(record, payload, engine, config, error=None):
    row = {key: record[key] for key in ("image_id", "gain_group", "sha256")}
    try:
        if payload is None:
            raise ValueError(error or "Image bytes unavailable")
        if sha256(payload).hexdigest() != record["sha256"]:
            raise ValueError("Source bytes differ from the indexed image")
        image = decode_uploaded_image(payload, filename=record["member"], content_type=None)
        result = engine.inspect_harness(image, config=config)
        summary = result.to_summary_dict()
        graph = result.graph
        return row | {
            "processing_status": "PROCESSED", "factory_status": result.overall_status,
            "occupancy_percent": next((m.value for m in result.measurements
                                       if m.measurement_id == "M-OCCUPANCY"), None),
            "endpoints": len(graph.endpoints) if graph else None,
            "junctions": len(graph.junctions) if graph else None,
            "branches": len(graph.branches) if graph else None,
            "nodes": len(graph.nodes) if graph else None,
            "unresolved_segments": graph.unresolved_segment_count if graph else None,
            "centreline_px": graph.total_wire_length_pixels if graph else None,
            "runtime_ms": result.processing_time_ms,
            "coordinate_evidence": {"endpoints": [asdict(p) for p in graph.endpoints],
                                    "junctions": [asdict(p) for p in graph.junctions],
                                    "nodes": [asdict(n) for n in graph.nodes]} if graph else None,
            "branch_path_lengths": summary["branches"],
            "junction_terminal_path_lengths": summary["junction_terminal_distances"],
            "branch_pair_path_lengths": summary["branch_pair_distances"],
            "unavailable_capabilities": [r.rule_id for r in result.rule_results if r.status == "NOT_EVALUATED"],
            "warnings": result.warnings, "errors": result.errors,
        }
    except MemoryError:
        raise
    except Exception as exc:
        return row | {"processing_status": "FAILED", "error_type": type(exc).__name__, "error": str(exc)}


def benchmark(manifest, destination: Path, config, start: int, limit: int | None, workers: int = 1):
    if start < 0 or (limit is not None and limit < 1):
        raise ValueError("Invalid benchmark range")
    if not 1 <= workers <= 8:
        raise ValueError("Choose 1 to 8 workers")
    engine = InspectionEngine()
    config = engine._validate_config(config)
    selected = manifest["images"][start:None if limit is None else start + limit]
    pending = {(item["source_id"], item["member"]): item for item in selected}
    stem = "benchmark" if start == 0 and limit is None else f"benchmark-{start}-{limit or 'end'}"
    summaries = []
    tasks = deque()
    executor = (ProcessPoolExecutor(max_workers=workers, initializer=cv2.setNumThreads, initargs=(1,))
                if workers > 1 else nullcontext())
    with executor as pool, private_output(destination / f"{stem}.jsonl") as stream:
        def write(row):
            stream.write(json.dumps(row, sort_keys=True, allow_nan=False) + "\n")
            summaries.append({key: row.get(key) for key in ("gain_group", "processing_status", *METRICS)})
            if len(summaries) % 25 == 0:
                print(f"Benchmark {stem}: {len(summaries)}/{len(selected)}", file=sys.stderr, flush=True)

        def emit(record, payload, error=None):
            if pool is None:
                write(benchmark_row(record, payload, engine, config, error))
            else:
                tasks.append(pool.submit(benchmark_row, record, payload, engine, config, error))
                if len(tasks) >= workers:
                    write(tasks.popleft().result())

        for info in manifest["sources"]:
            members_needed = {member for source_id, member in pending if source_id == info["source_id"]}
            if not members_needed:
                continue
            try:
                with open_source(Path(info["path"]), members_needed) as (actual, members):
                    if info["sha256"] != actual["sha256"] or info["source_id"] != actual["source_id"]:
                        raise ValueError("Source differs from manifest")
                    for member, _, payload, error in members:
                        record = pending.pop((info["source_id"], member), None)
                        if record:
                            emit(record, payload, error)
            except (OSError, ValueError, BadZipFile) as exc:
                for key in [key for key in pending if key[0] == info["source_id"]]:
                    emit(pending.pop(key), None, str(exc))
        for record in pending.values():
            emit(record, None, "Indexed member is missing")
        while tasks:
            write(tasks.popleft().result())

    commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=PROJECT, capture_output=True, text=True) if shutil.which("git") else None
    paths = ("inspection_engine.py", "harness_segmentation_service.py", "harness_graph_service.py", "cloud_io.py")
    write_json(destination / f"{stem}-summary.json", {
        "schema_version": 1, "purpose": "CHARACTERIZATION", "accuracy_status": "NOT_EVALUATED",
        "start": start, "limit": limit, "engine_version": ENGINE_VERSION, "configuration": config,
        "variant": engine.available_variants()[0], "model_status": asdict(engine.model_status),
        "git_commit": commit.stdout.strip() if commit and commit.returncode == 0 else None,
        "source_hashes": {name: sha256((PROJECT / "backend/app/services" / name).read_bytes()).hexdigest()
                          for name in paths},
        "runtime": {"python": platform.python_version(), "opencv": cv2.__version__,
                    "numpy": np.__version__, "pillow": PIL.__version__, "scikit_image": skimage.__version__,
                    "workers": workers, "opencv_threads_per_worker": 1 if workers > 1 else cv2.getNumThreads()},
        "by_gain": grouped_summary(summaries, METRICS), "requested": len(selected),
        "processed": sum(row["processing_status"] == "PROCESSED" for row in summaries),
        "failed": sum(row["processing_status"] == "FAILED" for row in summaries),
    })
