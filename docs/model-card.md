# Model card

The two JSON files contain compact logistic-regression models for the Sentinel-2 aquatic vegetation experiment. Each uses six predictors and runs on a CPU with NumPy.

| Weights | Training source | Intended scope |
| --- | --- | --- |
| [model-varthur.json](../model-varthur.json) | 13,108 valid labelled pixels from the available Varthur reference footprint on 20 March 2019 | Map macrophyte-like cover and compare with NDVI on nearby Bellandur |
| [model-saigon.json](../model-saigon.json) | 596 unique hand-labelled Sentinel-2 coordinates in the Saigon River data | Test transfer across regions with water-hyacinth and open-water training examples |

Inputs are blue, green, red, and near-infrared surface reflectance, NDVI, and green NDVI. The JSON stores feature normalization, the fitted weights, and a probability cut-off of 0.5. The [benchmark script](../lakeweed_benchmark.py) demonstrates inference and uses matching valid pixels for the model and the fixed NDVI baseline.

The Bellandur cover comparison uses a single same-day reference derived from published manually digitized maps. The historical replay highlights possible reappearance. Confirming species, separating drift from growth, and measuring reappearance accuracy require dated spatial observations from the cleanup period.
