"""Generate private manifests, distribution plots and review queues."""
from collections import defaultdict
from hashlib import sha256
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw

from .ingest import (
    MAX_MEMBERS, decode_record, grouped_summary, image_quality, open_source, private_directory, private_output, write_json,
)


def difference_hash(gray):
    small = cv2.resize(gray, (17, 16), interpolation=cv2.INTER_AREA)
    return int.from_bytes(np.packbits(small[:, 1:] > small[:, :-1]).tobytes(), "big")


def similarities(quality, images, threshold):
    if not 0 <= threshold <= 256:
        raise ValueError("Similarity distance must be in [0, 256]")

    def duplicates(rows, field):
        groups = defaultdict(list)
        for row in rows:
            if row[field] is not None:
                groups[row[field]].append(row["image_id"])
        return [dict(digest=key, image_ids=ids, verification="COMPUTED")
                for key, ids in sorted(groups.items()) if len(ids) > 1]

    exact = duplicates(images, "sha256")
    pixel = duplicates(quality, "pixel_sha256")
    pairs = {}
    pair_count = 0
    historical_threshold_count = 0
    closest = None
    closest_cross_gain = None
    hashes = [(row, int(row["dhash"], 16)) for row in quality]
    for i, (a, first) in enumerate(hashes):
        nearest = []
        for j, (b, second) in enumerate(hashes):
            if i == j or a["pixel_sha256"] == b["pixel_sha256"]:
                continue
            distance = (first ^ second).bit_count()
            if i < j:
                pair_count += distance <= threshold
                historical_threshold_count += distance <= 5
                closest = distance if closest is None else min(distance, closest)
                if a["gain_group"] and b["gain_group"] and a["gain_group"] != b["gain_group"]:
                    closest_cross_gain = distance if closest_cross_gain is None else min(distance, closest_cross_gain)
            if distance <= threshold:
                nearest.append((distance, b["image_id"]))
        for distance, other in sorted(nearest)[:3]:
            pairs[tuple(sorted((a["image_id"], other)))] = distance
    return {"schema_version": 1, "byte_identical": exact, "pixel_identical": pixel,
            "method": "horizontal 256-bit difference hash, INTER_AREA 17x16 grayscale, Hamming distance",
            "maximum_distance": threshold, "qualifying_pair_count": pair_count,
            "pairs_at_distance_at_most_5": historical_threshold_count,
            "closest_distance": closest, "closest_cross_gain_distance": closest_cross_gain,
            "selection": "Union of three nearest qualifying non-pixel-identical neighbors per image",
            "candidates": [{"image_ids": pair, "distance": distance, "verification": "UNREVIEWED",
                            "rationale": "Similar horizontal gradients; relationship requires review"}
                           for pair, distance in sorted(pairs.items())]}


def save_png(path, image):
    with private_output(path, "wb") as stream:
        image.save(stream, format="PNG")


def contact_sheet(rows, destination, group):
    cols, cell_w, cell_h = 4, 300, 224
    canvas = Image.new("RGB", (cols * cell_w, ((len(rows) + cols - 1) // cols) * cell_h), "white")
    draw = ImageDraw.Draw(canvas)
    for i, (row, thumbnail) in enumerate(rows):
        x, y = i % cols * cell_w, i // cols * cell_h
        canvas.paste(thumbnail, (x, y))
        draw.text((x + 5, y + 203), f"{group}  {row['image_id'][:16]}", fill="black")
    save_png(destination / f"contact-{group}.png", canvas)


def plot_distributions(rows, destination):
    keys = ("mean_luma", "dynamic_range", "bright_fraction", "highlight_clip_fraction",
            "laplacian_variance", "median_filter_residual_mae", "edge_density", "local_illumination_std")
    groups = sorted({row["gain_group"] or "unknown" for row in rows})
    colors = ["#285b92", "#b35624", "#258769", "#6749a2", "#8d324c"]
    canvas = Image.new("RGB", (1040, 75 + 208 * 4), "white")
    draw = ImageDraw.Draw(canvas)
    draw.text((15, 10), "Image quality distributions | common bins per metric; normalized within gain group", fill="black")
    draw.text((15, 30), "Gain groups, left to right within each bin: " + ", ".join(groups), fill="black")
    for i, key in enumerate(keys):
        x, y = 20 + i % 2 * 520, 65 + i // 2 * 208
        _, bins = np.histogram([row[key] for row in rows], bins=16)
        fractions = []
        for group in groups:
            values = [row[key] for row in rows if (row["gain_group"] or "unknown") == group]
            fractions.append(np.histogram(values, bins=bins)[0] / len(values))
        width = 26 / len(groups)
        scale = 133 / max(max(fraction) for fraction in fractions)
        draw.text((x, y), key, fill="black")
        draw.line((x, y + 160, x + 416, y + 160), fill="black")
        for j, fraction in enumerate(fractions):
            for k, proportion in enumerate(fraction):
                if proportion:
                    left = x + 26 * k + width * j
                    draw.rectangle((left, y + 159 - proportion * scale, left + width - .2, y + 159),
                                   fill=colors[j % len(colors)])
        draw.text((x, y + 168), f"{bins[0]:.5g}", fill="black")
        draw.text((x + 382, y + 168), f"{bins[-1]:.5g}", fill="black")
        draw.text((x + 425, y + 24), f"{133 / scale:.0%}", fill="black")
    save_png(destination / "quality-distributions.png", canvas)


def scan(paths, destination: Path, threshold: int, review_fraction: float):
    if not 0 <= threshold <= 256 or not 0 <= review_fraction <= .5:
        raise ValueError("Invalid exploratory review parameters")
    destination = destination.expanduser().resolve()
    paths = sorted({p.expanduser().resolve(strict=True) for p in paths}, key=lambda p: (p.name, str(p)))
    if len({path.name for path in paths}) != len(paths):
        raise ValueError("Source basenames must be unique within a manifest")
    if any(path == destination or path in destination.parents or destination in path.parents for path in paths):
        raise ValueError("Keep input sources and private output directories separate")
    destination = private_directory(destination)
    sources, images, quality = [], [], []
    thumbs = defaultdict(list)
    for path in paths:
        with open_source(path) as (source, members):
            sources.append(source)
            for member, size, payload, error in members:
                if len(images) >= MAX_MEMBERS:
                    raise ValueError("Combined image count exceeds the scan limit")
                record, image = decode_record(source, member, size, payload, error)
                images.append(record)
                if image is None:
                    continue
                metrics, histogram, channels, gray = image_quality(image)
                quality.append(metrics | {key: record[key] for key in ("image_id", "gain_group")} | {
                    "histogram": histogram, "channels": channels,
                    "pixel_sha256": sha256(f"{image.shape}:uint8:station-bgr:".encode() + image.tobytes()).hexdigest(),
                    "dhash": f"{difference_hash(gray):064x}",
                })
                # Keep only source coordinates and a bounded stock of uniformly spaced previews.
                group = record["gain_group"] or "unknown"
                existing = thumbs[group]
                ordinal = existing[-1][0] + 1 if existing else 0
                thumbnail = Image.fromarray(cv2.cvtColor(
                    cv2.resize(image, (300, 200), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2RGB))
                existing.append((ordinal, record, thumbnail))
                if len(existing) > 24:
                    # Remove the interior sample with the smallest gap between its neighbors.
                    index = min(range(1, 24), key=lambda i: existing[i + 1][0] - existing[i - 1][0])
                    existing.pop(index)

    keys = [key for key in quality[0] if key not in
            {"image_id", "gain_group", "histogram", "channels", "pixel_sha256", "dhash"}] if quality else []
    summary = grouped_summary(quality, keys)
    review = []
    for gain in summary:
        items = [row for row in quality if (row["gain_group"] or "unknown") == gain]
        for key, high in (("laplacian_variance", False), ("bright_fraction", True), ("dark_fraction", True),
                          ("median_filter_residual_mae", True)):
            if review_fraction == 0:
                continue
            bound = float(np.quantile([row[key] for row in items], 1 - review_fraction if high else review_fraction))
            review.extend({"image_id": row["image_id"], "metric": key, "value": row[key], "limit": bound,
                           "gain_group": gain, "verification": "PROVISIONAL"}
                          for row in items if (row[key] > bound if high else row[key] < bound))
    for gain, items in thumbs.items():
        contact_sheet([(row, thumbnail) for _, row, thumbnail in items], destination, gain)
    if quality:
        plot_distributions(quality, destination)
    write_json(destination / "quality.json", {"schema_version": 1, "records": quality, "by_gain": summary})
    write_json(destination / "similarity.json", similarities(quality, images, threshold))
    write_json(destination / "quality-review.json", {"schema_version": 1, "tail_fraction": review_fraction,
                                                     "candidates": review})
    write_json(destination / "manifest.json", {"schema_version": 1, "sources": sources, "images": images})
