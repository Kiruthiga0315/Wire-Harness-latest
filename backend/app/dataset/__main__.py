"""Local Phase 01 CLI. Run with PYTHONPATH=backend from the repository root."""
from argparse import ArgumentParser
import json
from pathlib import Path
from zipfile import BadZipFile

import cv2

from .annotation_io import export_image, import_labelme
from .benchmark import benchmark
from .characterize import scan
from .evaluate import EvaluationConfig, Prediction, evaluate
from .ingest import PRIVATE_ROOT, private_directory, write_json
from .mask_review import build_mask_package
from .review_selection import identity_queue, read_benchmark, select_images
from .records import (
    Annotation, Identity, Reference, SplitConfiguration, initial_records, partition,
    validate_annotations, validated_records,
)


def load(path):
    with path.open(encoding="utf-8") as stream:
        return json.load(stream)


def envelope(records):
    return {"schema_version": 1, "records": records}


def prepare(destination, manifest):
    identities, annotations = initial_records(manifest)
    for name, records, model in (("identities", identities, Identity), ("annotations", annotations, Annotation)):
        path = destination / f"{name}.json"
        existing = validated_records(load(path), model) if path.exists() else []
        if model is Annotation and existing:
            validate_annotations(envelope([item.model_dump() for item in existing]), manifest)
        overrides = {item.image_id: item.model_dump() for item in existing}
        defaults = {row["image_id"]: row for row in records}
        if overrides.keys() - defaults.keys():
            raise ValueError("Existing review records reference a different manifest")
        if model is Annotation:
            for image_id, row in overrides.items():
                row["coverage"] = defaults[image_id]["coverage"] | row["coverage"]
        write_json(path, envelope([overrides.get(row["image_id"], row) for row in records]))
    registry = destination / "factory-references.json"
    if registry.exists():
        validated_records(load(registry), Reference)
    else:
        write_json(registry, envelope([]) | {"scope": "AUTHORIZED_DATASET_SOURCES", "status": "NO_REGISTERED_REFERENCES"})


def split(destination, manifest, config_path):
    identities = validated_records(load(destination / "identities.json"), Identity)
    config = SplitConfiguration.model_validate(load(config_path)) if config_path else None
    similarity = load(destination / "similarity.json")
    related = [row["image_ids"] for row in similarity["pixel_identical"]]
    review = destination / "reviewed-related-groups.json"
    if review.exists():
        from .records import RelatedGroup
        related.extend(RelatedGroup.model_validate(item).image_ids for item in load(review)["records"])
    candidate = partition(manifest, identities, config, related)
    filename = destination / "partition.json"
    if filename.exists():
        previous = load(filename)
        locked = {row["image_id"] for row in previous["assignments"] if row["role"] == "LOCKED_FINAL"}
        current_locked = {row["image_id"] for row in candidate["assignments"] if row["role"] == "LOCKED_FINAL"}
        if locked and (locked != current_locked or previous["configuration"] != candidate["configuration"]):
            raise ValueError("Locked final assignments or their configuration would change")
    write_json(filename, candidate)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--private-dir", type=Path, default=PRIVATE_ROOT)
    commands = parser.add_subparsers(dest="command", required=True)
    index = commands.add_parser("scan", help="Index sources, measure quality and screen similarities")
    index.add_argument("source", nargs="+", type=Path)
    index.add_argument("--similarity-distance", type=int, default=20)
    index.add_argument("--review-tail-fraction", type=float, default=.05)
    commands.add_parser("prepare", help="Initialize annotation, reference and identity review records")
    exporter = commands.add_parser("export-image", help="Export a source-aligned private PNG for annotation")
    exporter.add_argument("image_id")
    importer = commands.add_parser("import-labelme", help="Import point, polygon and line geometry as provisional")
    importer.add_argument("image_id")
    importer.add_argument("input", type=Path)
    validator = commands.add_parser("validate", help="Validate annotation, reference or identity records")
    validator.add_argument("kind", choices=["annotations", "identities", "factory-references"])
    validator.add_argument("--input", type=Path)
    splitter = commands.add_parser("split", help="Assign whole verified groups according to approved counts")
    splitter.add_argument("--config", type=Path)
    runner = commands.add_parser("benchmark", help="Run the preserved inspection engine at source resolution")
    runner.add_argument("--settings", type=Path, help="Private JSON object of engine configuration overrides")
    runner.add_argument("--start", type=int, default=0)
    runner.add_argument("--limit", type=int)
    runner.add_argument("--workers", type=int, default=1)
    review = commands.add_parser("prepare-review", help="Assemble the private Phase 01.1 review and mask evidence")
    review.add_argument("--include", action="append", default=[], help="Add a manifest image ID; repeat to expand")
    review.add_argument("--annotations", type=Path, help="Private annotation envelope to review or score")
    evaluator = commands.add_parser("evaluate", help="Score predictions against independently verified references")
    evaluator.add_argument("--predictions", type=Path)
    evaluator.add_argument("--config", type=Path)
    args = parser.parse_args()
    cv2.setNumThreads(1)
    try:
        if args.command == "scan":
            scan(args.source, args.private_dir, args.similarity_distance, args.review_tail_fraction)
            return
        destination = private_directory(args.private_dir)
        manifest = load(destination / "manifest.json")
        if manifest.get("schema_version") != 1:
            raise ValueError("Unsupported manifest version")
        if args.command == "prepare":
            prepare(destination, manifest)
        elif args.command == "export-image":
            print(export_image(manifest, args.image_id, destination))
        elif args.command == "import-labelme":
            annotation = import_labelme(load(args.input), args.image_id, manifest)
            write_json(destination / f"annotation-import-{annotation.image_id}.json", envelope([annotation.model_dump()]))
        elif args.command == "validate":
            models = {"annotations": Annotation, "identities": Identity, "factory-references": Reference}
            document = load(args.input or destination / f"{args.kind}.json")
            rows = (validate_annotations(document, manifest) if args.kind == "annotations"
                    else validated_records(document, models[args.kind]))
            if args.kind == "identities":
                image_ids = {row["image_id"] for row in manifest["images"]}
                if any(row.image_id not in image_ids for row in rows):
                    raise ValueError("Identity references an unknown manifest image")
            print(f"Validated {len(rows)} {args.kind} records")
        elif args.command == "split":
            split(destination, manifest, args.config)
        elif args.command == "benchmark":
            settings = load(args.settings) if args.settings else {}
            benchmark(manifest, destination, settings, args.start, args.limit, args.workers)
        elif args.command == "prepare-review":
            provenance, benchmark_data = read_benchmark(destination, manifest)
            similarity = load(destination / "similarity.json")
            selection = select_images(manifest, load(destination / "quality.json"), benchmark_data,
                                      load(destination / "scene-review.json"), similarity, args.include)
            review_dir = private_directory(destination / "phase01-1")
            identities = identity_queue(manifest, load(destination / "identities.json"),
                                        similarity, load(destination / "partition.json"))
            review_annotations = review_dir / "roi-background-review.json"
            annotation_source = args.annotations or (
                review_annotations if review_annotations.exists() else destination / "annotations.json")
            annotations = validate_annotations(load(annotation_source), manifest)
            if args.annotations is None:
                images = {item["image_id"]: item for item in manifest["images"]}
                existing = {annotation.image_id: annotation for annotation in annotations}
                selected = {item["image_id"] for item in selection["records"]}
                for image_id in selected - existing.keys():
                    item = images[image_id]
                    existing[image_id] = Annotation(image_id=image_id, width=item["width"], height=item["height"])
                chosen = selected | (existing.keys() if review_annotations.exists() else set())
                annotations = [existing[key] for key in sorted(chosen)]
                write_json(review_annotations, envelope([annotation.model_dump() for annotation in annotations]))
            write_json(review_dir / "review-queue.json", selection)
            write_json(review_dir / "identity-review.json", identities)
            package = build_mask_package(manifest, selection, benchmark_data, provenance, annotations, review_dir)
            print(f"{len(package['records'])} review frames, {package['evaluated_images']} scored, {package['status']}")
        elif args.command == "evaluate":
            annotations = validate_annotations(load(destination / "annotations.json"), manifest)
            predictions = validated_records(load(args.predictions), Prediction) if args.predictions else []
            config = EvaluationConfig.model_validate(load(args.config)) if args.config else EvaluationConfig()
            result = evaluate(manifest, annotations, predictions, config)
            write_json(destination / "evaluation.json", result)
            print(result["status"])
    except (ValueError, OSError, BadZipFile) as exc:
        parser.exit(2, f"Dataset command failed: {exc}\n")


if __name__ == "__main__":
    main()
