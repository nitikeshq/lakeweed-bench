# LakeWeedBench

A satellite benchmark for aquatic weed cover and post-cleanup reappearance. Bellandur Lake is the first site.

[Hugging Face dataset](https://huggingface.co/datasets/nitikeshd/lakeweed-bench) · [Varthur model](https://huggingface.co/nitikeshd/lakeweed-bench-varthur) · [Saigon model](https://huggingface.co/nitikeshd/lakeweed-bench-saigon)

![Bellandur Lake before and after the 2017 deweeding campaign, with a map of possible vegetation reappearance](docs/bellandur-cleanup-heatmap.png)

## Run the benchmark

Clone this repository and use Python 3.11 or later.

```sh
python -m pip install -r requirements.txt
python lakeweed_benchmark.py
```

The [dataset](data/README.md) includes Sentinel-2 crops and aligned reference labels. Both trained CPU models are described in the [model card](docs/model-card.md). The benchmark refits the Varthur model from its labelled pixels and prints the metrics in [results.json](results.json). The original baseline uses NDVI ≥ 0.30.

Refit the Saigon model and reproduce its geographic cross-validation with the bundled source labels.

```sh
python lakeweed_model.py data/saigon/points_all.csv model-saigon.json --spatial-results saigon-holdout.json
```

## Measured cover classification

The test uses 30,387 usable Bellandur pixels on 20 March 2019. Models used no Bellandur labels during training. The local model trained on 13,108 usable pixels in the available portion of neighbouring Varthur Lake from the same overpass. The other model trained on 596 unique Saigon River coordinates.

| Method | Precision | Recall | F1 | False positives | False negatives |
| --- | ---: | ---: | ---: | ---: | ---: |
| NDVI ≥ 0.30 | 98.53% | 98.70% | 98.62% | 380 | 335 |
| Saigon model | 91.02% | 99.98% | 95.29% | 2,544 | 4 |
| Varthur model | 99.22% | 98.42% | 98.82% | 199 | 407 |

These scores describe cover agreement with one published map. The reference labels were extracted from the authors’ manually digitized high-resolution classifications in Figure A3 and registered to same-day Sentinel-2. Open water and algae are the negative class, and macrophytes are the positive class. Mixed figure colors were left unlabelled. Offsetting the Bellandur labels by up to one pixel in each direction changes the Varthur model’s F1 advantage to between 0.06 and 0.21 percentage points. This test has one overpass and two nearby lakes. [Registration sensitivity](registration-sensitivity.json)

## Historical cleanup replay

The replay uses scenes from 4 April 2017, 4 January 2018, and 3 February 2018. Within the 317.56 ha visible on all three dates, a pixel is flagged as possibly returning when it is classed as vegetation on the first and third dates and below the classifier threshold on the second.

NDVI flags 5.95 ha of possible return. The Varthur model flags 5.30 ha, with 2.11 ha flagged by both. These are predictions. The public historical sources do not provide reliable georeferenced masks for all three dates, so the benchmark does not score the historical change detections.

The [tribunal inspection and cleanup records](https://data-opencity.sgp1.cdn.digitaloceanspaces.com/Documents/Recent/Bengaluru-Bellandur-Lake-Inspection-report-31-May-2018.pdf#page=264) document the cleanup. The [data documentation](data/README.md) records imagery, labels, and attribution.
