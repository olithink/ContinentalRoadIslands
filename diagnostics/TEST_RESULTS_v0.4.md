# Version 0.4 – verification, 19 December 2026

All 19 unit/integration tests passed in Python 3.12. Run `python -m unittest -v test_analyze`.
The original 14 tests remain; new tests cover access independence, quality thresholds, adjacency review flags, and actual Swiss OSM connectivity.

## Real OSM local fixtures

Road-only fixtures are derived from OSM API XML, not synthetic geographical results. Node IDs, coordinates and way tags are retained. The expanded fixture covers Wengen, the Kleine Scheidegg, Grindelwald, Lauterbrunnen and Mürren; the Serdena fixture covers Isone and Alpe di Serdena. Both downloaded on 19 December 2026. Other small fixtures are retained from v0.3. Copyright © OpenStreetMap contributors (ODbL).

| Fixture | Motor profile | Road profile |
|---|---|---|
| Bernese Oberland, Wengen | Connected to Lauterbrunnen/Grindelwald | Separate, 15.119 km |
| Bernese Oberland, Mürren | Separate, 49.089 km | Separate, 14.387 km |
| Isone/Serdena | Separate, 12.346 km | Connected to Isone, shared component 39.577 km |
| Zermatt/Täsch | Connected | Connected, shared component 28.598 km |
| Chur | Main local component | Main local component, 47.548 km |

The two Bernese candidates are explicitly marked for quality review. Total lengths vary by profile and clip; these are not countrywide road lengths. The 12.346 km motor result reproduces the reported false positive. See results/bernese-oberland and results/serdena for the actual local candidate maps. They have no supplied extract polygon, so their coverage is marked unknown. No full Switzerland or planet rerun was performed.

## Regional PBF

Same Liechtenstein Geofabrik data (18 December 2026, 21:21:19 UTC), 0.3-km minimum. V0.3 motor: 25 candidates, after 23 boundary exclusions. V0.4 road: 10 candidates, after 8 boundary exclusions; all 10 with quality-adjacency review. The change in profile means the counts need not move in a particular direction in other regions.

## Provenance of new road-only PBFs

Source: https://api.openstreetmap.org/api/0.6/map?bbox=WEST,SOUTH,EAST,NORTH
Serdena: 8.980,46.100,9.066,46.142.
Bernese Oberland clips in order (overlaps deduplicated by actual object ID):
- 7.902,46.588,7.94,46.617
- 7.930,46.570,7.970,46.615
- 7.965,46.565,8.005,46.612
- 8.000,46.580,8.025,46.610
- 8.023,46.600,8.045,46.628
- 7.980,46.610,8.002,46.641
- 7.980,46.600,8.002,46.615
- 8.000,46.608,8.014,46.620
- 8.012,46.608,8.025,46.620
- 8.000,46.618,8.014,46.631
- 8.012,46.618,8.025,46.631
- 7.930,46.610,7.985,46.640
- 7.89,46.61,7.96,46.65
- 7.86,46.53,7.925,46.595
- 7.88,46.565,7.94,46.61

## Browser checks

The offline Bernese Oberland, Serdena and Liechtenstein maps were opened with headless Chromium; candidate list counts and first-candidate selection/popups were verified, with no JavaScript page errors. The Bernese Wengen popup correctly displays the quality warnings. The optional online basemap is unchanged from v0.3 and was not retested.

## Alaska full extract
Same Geofabrik data (18 December 2026), minimum 2 km. V0.3 motor: 473 candidates, V0.4 road: 252 candidates; 3 boundary exclusions, 163 candidates flagged for quality adjacency. Unchanged data hashes are recorded in the corresponding summaries. Road-profile lengths and candidate counts are not directly comparable to motor-profile counts. No exhaustive verification of actual Alaska road quality has been performed.
