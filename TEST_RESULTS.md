# Git-ready package – 0.5.1 + Canada

All 29 tests passed locally in Python 3.12: the 27 unchanged analyzer/ferry regression tests plus a network-free Canada downloader test and an embedded-map round-trip test covering all six archived HTML maps. The three archived example PBF SHA-256 hashes match their recorded summary hashes. No complete Canadian PBF download or country analysis has been run. GitHub Actions configuration is included but has not been run on GitHub.

# Version 0.5.1 – display patch verification

All 27 Python unit and integration tests passed. No geographic analysis changes. All six included maps regenerated from the original 0.5 HTML; their embedded results, land and coverage JSON compare equal before and after the patch. All GeoJSON and summary files are unchanged.

Chromium browser test using a temporary synthetic UI-only test record (not included as a geographical result): long German and Cyrillic name, 6,298.6 km, duplicated ferry warning. At viewport widths 1440, 768, 375 and 320 px, the distance remained on a single line within the item, with no overlap, and the warning appeared once in the list and popup. The real Aldan map still shows its ferry-dependent candidate in the relevant filter. No JavaScript errors observed. Online tiles were not re-tested.

The original 0.5 geographic verification is retained below.

# Version 0.5 – verification, 19 December 2026

Python 3.12. Run `python -m unittest -v`. The 19 existing tests and 8 additional ferry/localization tests pass (27 total).
New tests cover multi-way ferry groups, road-km invariance, river versus sea modes, passenger/winter tags, missing and unknown tags, relation tag inheritance, name selection/transliteration and genuine Aldan connectivity. 

## Actual OSM regional results

| Dataset | Minimum road km | Road-only candidates | River-mode candidates | Ferry-dependent | Boundary-excluded |
|---|---:|---:|---:|---:|---:|
| Aldan/Kolyma local API extract | 0.1 | 1 | 0 | 1 | 0 |
| Bernese Oberland local fixture | 1.0 | 5 | 5 | 0 | 0 |
| Liechtenstein Geofabrik | 0.3 | 10 | 10 | 0 | 8 |

Aldan: Road-only candidate 15.034 road km is merged into the local main graph of 57.185 road km (without counting ferry length). Four actual OSM ferry ways in two groups connect the two components: Kolyma trunk ferry ways 50584999, 50585052, 55262773 and summer ferry way 1071286583. No place name was assigned to this small road component. The regional result is NOT evidence that the whole Magadan–Yakutsk route is connected, or that its seasonal ferries are in service on a particular date.

Source: OSM API XML from 19 Dec 2026, bbox 134.75,62.56,135.06,62.76, filtered as described in tests/create_aldan_fixture.py, retaining original OSM nodes/coordinates/tags. Original API XML can be fetched with the URL in that script (current data will change). Data license ODbL. Coverage unknown (no formal .poly); the other local Swiss fixture is similarly marked incomplete.

Bernese Oberland: Wengen 15.119 km, Mürren 14.387 km; both remain flagged for road-quality review. Liechtenstein matches version 0.4 count. Original Swiss regression fixtures and verification details are retained in diagnostics/TEST_RESULTS_v0.4.md.

HTML: Chromium headless opened the Aldan result, default filter showed zero candidates, ferry-dependent filter showed one road component and the popup with four dashed ferry sections. Wengen search on the Bernese map returned the expected entry; no JavaScript page errors. Online basemap uses the unchanged v0.4 provider/fallback; live tile delivery not retested here.

Full Peru, Siberia, Far East, Switzerland and planet data were not run for 0.5. No global ranking or new claims about their totals. See examples/ for the actual regional outputs (archived from the original results/ directory).
