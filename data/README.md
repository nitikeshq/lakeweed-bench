# Data

| File | Contents |
| --- | --- |
| `2017-04-04.npz`, `2018-01-04.npz`, `2018-02-03.npz` | Three dates in the Bellandur cleanup replay, aligned to the same 10 m grid |
| `2019-03-20.npz` | Same-day Sentinel-2 scene covering Bellandur and part of Varthur |
| `historical-footprint.npy` | Boolean mask for the fixed Bellandur outline used in the replay |
| `reference-2019.npz` | Two aligned research reference masks, plus the underlying category grid |
| `reference-2019-registration.json` | Image-registration transforms, landmark residuals, and class counts |
| `saigon/points_all.csv` | 597 source samples, representing 596 distinct locations |

Each Sentinel-2 scene contains blue, green, red, and near-infrared surface reflectance, a Scene Classification Layer, the affine transform, and EPSG code. The benchmark uses SCL classes 4, 5, and 6 and valid reflected values. Each scene's companion JSON provides its original STAC item and band URLs.

The `bellandur` and `varthur` reference arrays use 0 for unlabelled, 1 for water or algae, and 2 for macrophytes. The `class_map` array distinguishes water (1), macrophytes (2), and algae (3). `transform` and `epsg` identify the aligned pixel grid. The masks are from one date and support cover evaluation.

## Attribution and terms

- **Sentinel-2 crops and the heatmap.** Contains modified Copernicus Sentinel data [2017, 2018, 2019]. Published under the [Copernicus Sentinel data legal notice](https://ewds.climate.copernicus.eu/licences/ec-sentinel). The original Level-2A scenes are catalogued by [Element 84 Earth Search](https://github.com/Element84/earth-search/blob/main/docs/collections/sentinel-2-l2a.md).
- **2019 reference masks.** Adapted from the manually digitized cover maps in Figure A3 of Bareuther, Klinge and Buerkert (2020). The article is under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Changes include extracting the category colors, masking ambiguous pixels, georegistering to Sentinel-2, resampling to 10 m, and grouping water with algae in the binary labels. The masks contain class IDs derived from the published maps. [Source study and figure](https://doi.org/10.3390/rs12223843)
- **Historical footprint.** Rasterized from Karnataka State Remote Sensing Applications Centre lake geometry, credited to Vaidyanathan R by OpenCity and listed there as public domain. This is a fixed mapped outline. [Source geometry and terms](https://data.opencity.in/dataset/lakes-and-ponds-in-bengaluru-district/resource/11617e96-5aa2-4f2d-8df3-89727b6a75f3)
- **Saigon training points.** Source data and provenance are documented next to the CSV in [saigon/](saigon/README.md).
