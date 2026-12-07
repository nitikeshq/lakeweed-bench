"""Fit a lightweight classifier to labelled Sentinel-2 spectra and compare with NDVI."""

import argparse
import csv
import json
from pathlib import Path

import numpy as np


BANDS = ("blue", "green", "red", "nir")
CSV_BANDS = ("B2", "B3", "B4", "B8")
FEATURES = (*BANDS, "ndvi", "green_ndvi")
NDVI_CUTOFF = 0.30
REGULARIZATION = 0.01


def index(first, second):
    a, b = first - second, first + second
    return np.divide(a, b, out=np.zeros_like(a), where=np.abs(b) > 1e-6)


def features(bands):
    blue, green, red, nir = bands
    return np.stack((blue, green, red, nir, index(nir, red),
                     index(nir, green)), axis=-1)


def load_training(path, include_longitude=False):
    seen = {}
    labels = []
    spectra = []
    with open(path, encoding="utf-8-sig", newline="") as handle:
        for row in csv.DictReader(handle):
            location = (float(row["Lon"]), float(row["Lat"]))
            target = {"WH": 1, "W": 0}[row["Label"]]
            if location in seen:
                if seen[location] != target:
                    raise ValueError(f"Conflicting labels at {location}.")
                continue
            seen[location] = target
            labels.append(target)
            spectra.append([float(row[band]) for band in CSV_BANDS])
    observations = features(np.array(spectra).T), np.array(labels)
    if include_longitude:
        return *observations, np.array([location[0] for location in seen])
    return observations


def logistic(value):
    return 1 / (1 + np.exp(-np.clip(value, -35, 35)))


def train(samples, targets):
    samples = np.asarray(samples, dtype=np.float64)
    targets = np.asarray(targets, dtype=np.float64)
    center = samples.mean(axis=0)
    spread = samples.std(axis=0)
    spread[spread < 1e-8] = 1
    x = np.column_stack((np.ones(len(samples)), (samples - center) / spread))
    penalty = np.eye(x.shape[1]) * REGULARIZATION
    penalty[0, 0] = 0
    weights = np.zeros(x.shape[1])
    for _ in range(35):
        p = logistic(x @ weights)
        residual = x.T @ (p - targets) / len(samples) + penalty @ weights
        hessian = x.T @ (x * (p * (1 - p))[:, None]) / len(samples) + penalty
        step = np.linalg.solve(hessian, residual)
        weights -= step
        if np.max(np.abs(step)) < 1e-8:
            break
    return {
        "type": "l2-logistic-regression",
        "bands": list(BANDS),
        "features": list(FEATURES),
        "center": center.tolist(),
        "scale": spread.tolist(),
        "intercept": float(weights[0]),
        "coefficients": weights[1:].tolist(),
        "probability_threshold": 0.5,
        "regularization": REGULARIZATION,
        "training_count": len(targets),
        "training_positive_count": int(targets.sum()),
    }


def predict(model, samples):
    normalized = (samples - np.array(model["center"])) / np.array(model["scale"])
    score = logistic(normalized @ np.array(model["coefficients"]) + model["intercept"])
    return score >= model["probability_threshold"]


def scores(actual, predicted):
    actual, predicted = np.asarray(actual, bool), np.asarray(predicted, bool)
    tp = int((actual & predicted).sum())
    fp = int((~actual & predicted).sum())
    fn = int((actual & ~predicted).sum())
    tn = int((~actual & ~predicted).sum())

    def divide(num, den):
        return num / den if den else None

    return {
        "tp": tp, "fp": fp, "fn": fn, "tn": tn,
        "precision": divide(tp, tp + fp),
        "recall": divide(tp, tp + fn),
        "f1": divide(2 * tp, 2 * tp + fp + fn),
        "iou": divide(tp, tp + fp + fn),
        "observations": tp + fp + fn + tn,
    }


def scene_features(scene):
    bands = np.stack([scene[band] for band in BANDS])
    valid = (np.all(np.isfinite(bands), axis=0)
             & (scene["nir"] > 0) & np.isin(scene["scl"], (4, 5, 6)))
    return features(bands), valid


def evaluate(scene, labels, model, selection=None):
    data, valid = scene_features(scene)
    keep = valid & np.isin(labels, (1, 2))
    if selection is not None:
        keep &= selection
    actual, observed = labels[keep] == 2, data[keep]
    if not actual.any() or actual.all():
        raise ValueError("Each evaluation footprint needs both label classes.")
    return {
        "ndvi_0_30": scores(actual, observed[:, 4] >= NDVI_CUTOFF),
        "spectral_model": scores(actual, predict(model, observed)),
    }


def spatial_cross_validation(samples, targets, longitudes):
    edges = np.linspace(longitudes.min(), longitudes.max(), 6)
    blocks = np.digitize(longitudes, edges[1:-1])
    ndvi = samples[:, 4]
    predicted = np.zeros(len(targets), dtype=bool)
    tuned_ndvi = np.zeros(len(targets), dtype=bool)
    for i, (lower, upper) in enumerate(zip(edges[:-1], edges[1:])):
        test = blocks == i
        # Keep training points at least 0.025° of longitude from each test block.
        fit = (longitudes < lower - 0.025) | (longitudes > upper + 0.025)
        if not test.any() or np.unique(targets[fit]).size != 2:
            raise ValueError("The spatial holdout needs five populated blocks and both training classes.")
        model = train(samples[fit], targets[fit])
        predicted[test] = predict(model, samples[test])
        cutoff = max(
            np.linspace(-0.2, 0.6, 161),
            key=lambda t: scores(targets[fit], ndvi[fit] >= t)["f1"] or 0,
        )
        tuned_ndvi[test] = ndvi[test] >= cutoff
    return {
        "scope": "Five buffered longitude blocks on the Saigon source dataset.",
        "ndvi_0_30": scores(targets, ndvi >= NDVI_CUTOFF),
        "ndvi_tuned_in_fold": scores(targets, tuned_ndvi),
        "spectral_model": scores(targets, predicted),
    }


def write_json(path, result):
    path.write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("training_csv", type=Path)
    parser.add_argument("weights_json", type=Path)
    parser.add_argument("--spatial-results", type=Path)
    options = parser.parse_args()
    training_x, training_y, longs = load_training(options.training_csv, include_longitude=True)
    model = train(training_x, training_y)
    model["training_source"] = "Janssens et al., Saigon River Sentinel-2 sample points"
    write_json(options.weights_json, model)
    if options.spatial_results:
        write_json(options.spatial_results, spatial_cross_validation(training_x, training_y, longs))
    print(f"Trained on {len(training_y)} distinct labelled coordinates.")
