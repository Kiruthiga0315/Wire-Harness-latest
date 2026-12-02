"""Numerical metrics over independently reviewed reference data."""
from collections import Counter
from math import isfinite

import numpy as np
from scipy.optimize import linear_sum_assignment
from scipy.spatial.distance import cdist


def ratio(numerator, denominator):
    return numerator / denominator if denominator else None


def mask_metrics(predicted, expected, *, valid=None):
    predicted, expected = np.asarray(predicted), np.asarray(expected)
    if (predicted.shape != expected.shape or predicted.ndim != 2 or not predicted.size
            or predicted.dtype != bool or expected.dtype != bool):
        raise ValueError("Masks must be aligned nonempty boolean 2D arrays")
    if valid is not None:
        valid = np.asarray(valid)
        if valid.shape != predicted.shape or valid.dtype != bool or not valid.any():
            raise ValueError("Scoring domain must be an aligned boolean mask with eligible pixels")
        predicted, expected = predicted[valid], expected[valid]
    tp = int(np.count_nonzero(predicted & expected))
    fp = int(np.count_nonzero(predicted & ~expected))
    fn = int(np.count_nonzero(~predicted & expected))
    tn = predicted.size - tp - fp - fn
    return {"tp": tp, "fp": fp, "fn": fn, "tn": tn, "iou": ratio(tp, tp + fp + fn),
            "dice": ratio(2 * tp, 2 * tp + fp + fn), "precision": ratio(tp, tp + fp),
            "recall": ratio(tp, tp + fn), "false_foreground_rate": ratio(fp, fp + tn)}


def unpack_mask(counts, width, height):
    if not counts or counts[0] < 0 or any(n <= 0 for n in counts[1:]) or sum(counts) != width * height:
        raise ValueError("Invalid mask RLE length or runs")
    return np.repeat(np.arange(len(counts)) % 2 == 1, counts).reshape(height, width)


def matching(predicted, expected, tolerance):
    if not isfinite(tolerance) or tolerance < 0:
        raise ValueError("Provide a finite nonnegative matching tolerance in pixels")
    p, r = np.asarray(predicted, dtype=float), np.asarray(expected, dtype=float)
    for points in (p, r):
        if points.size and (points.ndim != 2 or points.shape[1] != 2 or not np.isfinite(points).all()):
            raise ValueError("Expected finite xy coordinates")
    if max(len(p), len(r)) > 2000:
        raise ValueError("Localization is limited to 2000 points per side per image")
    pairs = []
    if len(p) and len(r):
        distances = cdist(p, r)
        eligible = distances <= tolerance
        # Scale valid costs to [0,1]. An extra dummy costs more than all real matches combined.
        penalty = min(len(p), len(r)) + 1
        costs = np.full((len(p), len(r) + len(p)), penalty, dtype=float)
        costs[:, :len(r)] = np.where(eligible, distances / max(1, tolerance), penalty * 2)
        rows, cols = linear_sum_assignment(costs)
        pairs = [(int(i), int(j), float(distances[i, j]))
                 for i, j in zip(rows, cols) if j < len(r) and eligible[i, j]]
    count = len(pairs)
    return {"count_error": len(p) - len(r), "absolute_count_error": abs(len(p) - len(r)),
            "matched": count, "unmatched_predictions": len(p) - count,
            "unmatched_reference": len(r) - count, "precision": ratio(count, len(p)),
            "recall": ratio(count, len(r)), "mean_error_px": ratio(sum(x[2] for x in pairs), count),
            "matches": pairs}


def topology(pred_points, ref_points, pred_edges, ref_edges, tolerance):
    nodes = matching(pred_points, ref_points, tolerance)
    mapping = {pred: ref for pred, ref, _ in nodes["matches"]}
    if any(not (0 <= u < n and 0 <= v < n) for edges, n in
           ((pred_edges, len(pred_points)), (ref_edges, len(ref_points))) for u, v in edges):
        raise ValueError("Graph edge endpoint index is invalid")
    mapped = Counter(tuple(sorted((mapping[u], mapping[v])))
                     for u, v in pred_edges if u in mapping and v in mapping)
    reference = Counter(tuple(sorted(edge)) for edge in ref_edges)
    matched = sum((mapped & reference).values())
    return {"nodes": nodes, "matched_edges": matched,
            "unmatched_predicted_edges": len(pred_edges) - matched,
            "unmatched_reference_edges": len(ref_edges) - matched,
            "unresolved_predicted_edges": len(pred_edges) - sum(mapped.values()),
            "reference_edges_with_unmatched_nodes": sum(u not in mapping.values() or v not in mapping.values()
                                                        for u, v in ref_edges),
            "edge_precision": ratio(matched, len(pred_edges)), "edge_recall": ratio(matched, len(ref_edges)),
            "connectivity_agreement": ratio(matched, len(pred_edges) + len(ref_edges) - matched)}


def measurements(predicted, expected):
    predicted, expected = np.array(predicted, dtype=float), np.array(expected, dtype=float)
    if (predicted.shape != expected.shape or predicted.ndim != 1 or not predicted.size
            or not np.all(np.isfinite(predicted)) or not np.all(np.isfinite(expected))):
        raise ValueError("Provide paired finite measurements")
    error = predicted - expected
    return {"absolute_errors": np.abs(error).tolist(), "mae": float(np.abs(error).mean()),
            "rmse": float(np.sqrt(np.square(error).mean())), "bias": float(error.mean()),
            "absolute_relative_errors": [abs(float(err) / float(actual)) if actual != 0 else None
                                         for err, actual in zip(error, expected)]}


def classification(predicted, expected):
    if len(predicted) != len(expected):
        raise ValueError("Provide aligned reviewed classification cases")
    pairs = Counter(zip(expected, predicted))
    excluded = {"UNKNOWN", "AMBIGUOUS", "NO_OBJECT"}
    classes = sorted((set(predicted) | set(expected)) - excluded)
    scored = {(ref, pred): n for (ref, pred), n in pairs.items() if ref not in {"UNKNOWN", "AMBIGUOUS"}}
    return {"confusion": [{"reference": ref, "predicted": pred, "count": count}
                          for (ref, pred), count in sorted(pairs.items())],
            "per_class": {label: {
                "precision": ratio(scored.get((label, label), 0),
                                   sum(n for (_, pred), n in scored.items() if pred == label)),
                "recall": ratio(scored.get((label, label), 0),
                                sum(n for (ref, _), n in scored.items() if ref == label)),
            } for label in classes},
            "unknown_predictions": predicted.count("UNKNOWN"),
            "ambiguous_predictions": predicted.count("AMBIGUOUS"),
            "excluded_references": expected.count("UNKNOWN") + expected.count("AMBIGUOUS")}
