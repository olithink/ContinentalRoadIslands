# Data and third-party attribution

The project's MIT license applies to the original program and documentation, not the OpenStreetMap database or third-party assets.

* **OpenStreetMap:** © OpenStreetMap contributors; the included OSM database excerpts and extracted road geometries are available under the [Open Database License 1.0 (ODbL)](https://opendatacommons.org/licenses/odbl/1-0/). See [OpenStreetMap copyright and attribution](https://www.openstreetmap.org/copyright). This applies to the fixtures, Geofabrik extracts, coverage outlines, exported road data and corresponding embedded road data in example maps. The examples include the OSM-derived data as GeoJSON alongside their HTML and the exact local PBF inputs in `tests/fixtures/`.
* **Geofabrik:** [download.geofabrik.de](https://download.geofabrik.de/), source for country extracts and their boundary polygons. The bundled Liechtenstein snapshot is timestamped 2026-12-18T21:21:19Z in its PBF header (see the example summary for hash and parameters).
* **Local API fixtures:** actual OSM nodes, ways and relevant tags from documented regional API downloads; fixture generators, extraction parameters and verification descriptions are in `tests/`, `TEST_RESULTS.md` and `diagnostics/TEST_RESULTS_v0.4.md`. These local clips are incomplete and are not national or global surveys.
* **Natural Earth:** 1:10m land dataset, public domain ([terms of use](https://www.naturalearthdata.com/about/terms-of-use/)).
* **Leaflet 1.9.4:** BSD-2-Clause, original license in `assets/LEAFLET-LICENSE.txt`.
* **MapLibre GL JS 5.6.1 and MapLibre GL Leaflet 0.1.3:** original license notices embedded in `assets/map.template.html`. The latter includes a small null-safe cleanup modification.
* **Optional online map:** OpenFreeMap, OpenMapTiles and OSM contributors. The offline examples do not bundle online map tiles; the map displays the applicable attribution when used.

Canada, Peru, Siberia and Far East country/region PBF files are not included. Downloading them locally does not modify the archived test fixtures.
