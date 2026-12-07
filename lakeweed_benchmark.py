"""Reproduce comparisons on an aligned reference image and the historic cleanup sequence."""

import json
from pathlib import Path

import numpy as np

from lakeweed_model import NDVI_CUTOFF, evaluate, predict, scene_features, train


def likely_return(first, second, third, keep):
    return keep & first & ~second & third


def history_comparison(scenes, footprint, model):
    for scene in scenes:
        if (scene["red"].shape != footprint.shape
                or not np.array_equal(scene["transform"], scenes[0]["transform"])
                or int(scene["epsg"]) != int(scenes[0]["epsg"])):
            raise ValueError("Historical rasters must share the same footprint and pixel grid.")
    scene_data = [scene_features(scene) for scene in scenes]
    joint = footprint & np.logical_and.reduce([valid for _, valid in scene_data])
    ndvi = [features[..., 4] >= NDVI_CUTOFF for features, _ in scene_data]
    learned = [predict(model, features) for features, _ in scene_data]
    baseline_return = likely_return(*ndvi, joint)
    model_return = likely_return(*learned, joint)
    pixel_ha = abs(float(scenes[0]["transform"][0] * scenes[0]["transform"][4])) / 10_000

    def area(mask):
        return round(int(mask.sum()) * pixel_ha, 2)

    return {
        "scope": "Prediction comparison on the historical images. Return labels unavailable.",
        "common_area_ha": area(joint),
        "ndvi_cover_ha": [area(m & joint) for m in ndvi],
        "model_cover_ha": [area(m & joint) for m in learned],
        "ndvi_possible_return_ha": area(baseline_return),
        "model_possible_return_ha": area(model_return),
        "overlap_ha": area(baseline_return & model_return),
    }


def local_comparison(scene, bellandur, varthur, source_model):
    observed, valid = scene_features(scene)
    train_at = valid & np.isin(varthur, (1, 2))
    test_at = valid & np.isin(bellandur, (1, 2))
    if (train_at & test_at).any():
        raise ValueError("Training and holdout pixels overlap.")
    local_model = train(observed[train_at], varthur[train_at] == 2)
    local_model["training_source"] = "Bareuther et al. Fig. A3, Varthur, 20 March 2019"
    source = evaluate(scene, bellandur, source_model)
    local = evaluate(scene, bellandur, local_model)
    return {
        "scope": "Bellandur vegetation cover on one 2019 scene, using digitized published masks",
        "ndvi_0_30": source["ndvi_0_30"],
        "saigon_model": source["spectral_model"],
        "varthur_model": local["spectral_model"],
    }, local_model


if __name__ == "__main__":
    data = Path(__file__).resolve().parent / "data"
    with (data.parent / "model-saigon.json").open() as handle:
        model = json.load(handle)
    historical = ("2017-04-04", "2018-01-04", "2018-02-03")
    scenes = [dict(np.load(data / f"{day}.npz")) for day in historical]
    footprint = np.load(data / "historical-footprint.npy").astype(bool)
    result = {"historical": history_comparison(scenes, footprint, model)}
    reference = data / "reference-2019.npz"
    if reference.exists():
        with np.load(reference) as labels, np.load(data / "2019-03-20.npz") as scene:
            if (not np.array_equal(scene["transform"], labels["transform"])
                    or int(scene["epsg"]) != int(labels["epsg"])):
                raise ValueError("The reference and its Sentinel-2 scene must share a pixel grid.")
            if "varthur" in labels:
                result["bellandur_2019"], local_model = local_comparison(
                    scene, labels["bellandur"], labels["varthur"], model
                )
                result["historical_varthur_model"] = history_comparison(scenes, footprint, local_model)
            else:
                result["bellandur_2019"] = evaluate(scene, labels["bellandur"], model)
    print(json.dumps(result, indent=2))
