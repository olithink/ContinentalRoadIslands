# Continental Road Islands 0.5.1

MIT-licensed research prototype for physically or legally motor-accessible disconnected road networks in OSM. Uses Union-Find on shared OSM node IDs, excluding ice/winter roads and geographical islands, and including verified inland vehicle ferries by default. Includes an offline world map and optional OpenFreeMap online background, with automatic offline fallback.

## Quick start

Python 3.10+ (Python 3.12 verified) and Bash are required. The included small Liechtenstein extract and land mask allow an offline test after installing dependencies:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest -v
python analyze.py tests/fixtures/liechtenstein-geofabrik.osm.pbf \
  --land data/ne_10m_land.zip --coverage data/liechtenstein.poly \
  --min-km 0.3 --out results/liechtenstein
open results/liechtenstein/map.html
```

On Linux or Windows, open the generated HTML file in a browser instead of using macOS `open`. Python tests are also configured in GitHub Actions.

See [archived regional maps and results](examples/README.md) for real test data. These are research candidates, not verified travel directions or a global ranking. This repository includes the archived 0.5.1 code, the Canada downloader extension, reproducible small fixtures and CI configuration. Downloaded country extracts and newly generated results are ignored by Git.

## Canada

```bash
./download_data.sh canada
python analyze.py data/canada.osm.pbf \
  --land data/ne_10m_land.zip --coverage data/canada.poly \
  --min-km 1 --out results/canada
open results/canada/map.html
```

The standard river-ferry profile is used unless overridden. Canada is a large regional extract; substantial RAM and disk space may be needed. No complete Canada analysis has been performed for this release. The downloader is tested without network traffic.

## Patch 0.5.1 — display only

- The warning "Fähranbindung unklar" is shown only once in the list and popup.
- Kilometres stay on one line; long place names wrap independently.
- Graph analysis, road lengths, ferry policy and geographic filters are unchanged.
- Existing HTML maps can be upgraded without reloading the PBF, the land mask or any Python dependencies:

```bash
python rerender.py /path/to/old/results/far-east/map.html \
  --out /path/to/old/results/far-east/map_v0.5.1.html
```

This extracts the original embedded result, land and coverage JSON, preserving even the ferry-dependent overlay. The original HTML is left unchanged; the output identifies the original analysis version and the new map version. Repeat for `road_only_map.html` if desired. GeoJSON input remains supported with the original options.

## Upgrade from 0.1–0.5

Keep your downloaded data and original results. Extract this release into its own directory, activate your existing Python 3.10+ environment (or create one), and install requirements again because 0.5 adds AnyAscii for international display (SciPy remains required). Python 3.12 was tested.

```bash
cd ContinentalRoadIslands
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Reuse an already downloaded Swiss PBF and its matching coverage polygon (no new download needed):

```bash
python analyze.py /path/to/data/switzerland.osm.pbf \
  --land data/ne_10m_land.zip \
  --coverage /path/to/data/switzerland.poly \
  --road-policy road --min-km 1 --out results/switzerland
open results/switzerland/map.html
```

Or download the data (current Geofabrik snapshot, can differ from the original 0.1 snapshot):

```bash
./download_data.sh switzerland
python analyze.py data/switzerland.osm.pbf --land data/ne_10m_land.zip \
  --coverage data/switzerland.poly --min-km 0.5 --out results/switzerland
```

 `download_data.sh` supports `alaska`, `canada`, `liechtenstein`, `switzerland`, `peru`, `siberia`, `far-east` and `land`. Reuse existing PBF and matching .poly files; no new download is necessary. A real Liechtenstein PBF and local road/ferry fixtures are bundled in `tests/fixtures/`; the fixed example outputs are in `examples/`. 
   
## Ferry connectivity (new in 0.5)

`--ferries river` is the default. First the original road-only Union-Find graph is built. A second Union-Find step incorporates inland vehicle ferries, using exactly shared OSM node IDs, including chains of multiple ferry ways. Road lengths count only road segments, never the ferry distance. 
   
* `--ferries river`: motor-vehicle ferries across inland rivers and lakes only, as inferred from tags and the Natural Earth coastline.
* `--ferries none`: road-only connectivity, including the 0.4 road quality and border rules.
* `--ferries all`: include tagged vehicle ferries even across coastal waters; geographic islands are still excluded as separate result networks.
   
Positive vehicle evidence: `motorcar`, `motor_vehicle`, `vehicle`, `electric_car` or a road-class `ferry=*`. Explicit motor-vehicle prohibition, passenger-only classification, ice/winter-only routes and explicitly disused routes are not accepted. Vehicle-unknown or missing geometry ferries are not used to merge components and trigger review flags at attached roads. Summer-season ferries count; winter roads remain excluded. Ferry way tags override agreed tags inherited from ferry relations; relation-only ways lacking highway tags are treated as ferry ways. Ordinary highway ways that happen to be members of a ferry relation are not automatically treated as waterborne.
   
Water classification uses the dissolved Natural Earth coastal polygons with interior lake holes filled: the entire ferry line must be inside this mask. This is a conservative approximation, not an OSM waterbody routing analysis. Near-coastal estuaries, coarse coastlines, omitted ferry connections and tagging ambiguities can cause false positives or false merges. Sea/unclear routes are kept separate in river mode; the adjacent candidate receives a warning. No coordinate snapping or assumption of ferry availability on a specific day. 
   
```bash
python analyze.py data/far-east.osm.pbf --land data/ne_10m_land.zip \
  --coverage data/far-east.poly --min-km 1 --out results/far-east
open results/far-east/map.html
```
   
Additional output:
- `networks.geojson`, `map.html`: final candidates; map includes an optional blue ferry-dependent layer, disabled by default.
- `road_only_networks.geojson`, `road_only_map.html`: individual original road-only candidates for the same input/profile; ferry-dependent status indicates a connection to the designated main network through accepted ferries.
- `ferry_dependent.geojson`: road-only candidates now attached to the main network. This list uses the same minimum length and land/coverage criteria, so it is not every ferry-served road.
- `ferry_audit.json`: counts and accepted ferry groups with original way IDs and road component contacts. Accepted ferry lines are stored separately and shown dashed on selection.
   
A ferry joining two isolated road networks yields one larger isolated network. A route reaching the extract boundary can exclude the merged component under the existing boundary policy. The road-only comparison is not a second independent geographic proof.
   
## International names (new in 0.5)

Priority: OSM `name:de`, `name:en`, `int_name`, then original `name` (non-Latin script transliterated by AnyAscii). Latin-script diacritics are preserved on original names. The original spelling remains searchable and visible in parentheses when different; for example, Jakutsk (Якутск) if the German tag exists, otherwise the available international spelling or automatic transliteration. Automatic transliteration is not necessarily the official local romanization. GeoJSON preserves name, original name, preferred name and source in place associations.

## Three road profiles (new default: road)

* `--road-policy road` (default since 0.4): **physical road quality, not legal access**. Accept ordinary road classes (including unclassified, residential and service), whether paved or gravel, and regardless of `access=no`, `motor_vehicle=no`, private, permit, one-way or conditional access. The road-only pass excludes ferries and explicitly tagged ice/winter roads; a separate ferry pass applies the selected ferry profile. Positive motor-class tags may establish that a mapped pedestrian street or atypical path is a motor-capable way (e.g. Zermatt); negative tags do not break a road link.
* `--road-policy motor`: legacy v0.3 interpretation with explicit motor access bans, unchanged. 
* `--road-policy physical`: legacy broad graph including rough tracks and road-class ways even with access bans, unchanged. Useful as a sensitivity check.

The new profile excludes `smoothness=very_bad/horrible/very_horrible/impassable` for all road classes. For `highway=track` (agricultural/forestry/etc. track rather than a normal OSM road class), it also excludes `smoothness=bad` and `tracktype=grade3/4/5`. A remaining track is accepted only with positive road-quality evidence: grade1, smoothness excellent/good/intermediate, or paved/asphalt/concrete/paving-stone surface. A grade2 gravel track with no smoothness evidence is thus excluded, whereas a gravel **unclassified or residential road** is accepted even without smoothness tags. The distinction deliberately errs toward not treating an unspecified agricultural track as a regular road. These thresholds are a reproducible research convention, not a universal definition of actual passenger-car driveability. Even a bad-smoothness track can be driveable by some cars; the definition is narrower than physical access.

**Uncertainty:** Missing quality tags can produce false positive road islands, particularly where real roads are mapped as tracks. Candidates sharing nodes with excluded rough or unknown-quality ways receive explicit review flags and counts in `quality_contact_counts`. This is an adjacency warning, not proof that the rejected way reaches the main network. The summary records the quality-review candidate count and excluded way counts by reason. No location-specific exceptions, no barrier/access checks for ordinary roads, no proof of actual travel legality or road passability. Compare with `physical` for sensitivity; results from different profiles are not directly comparable in total km.

## Place names (Chur fix)

Version 0.1 attached place names based on proximity to any candidate road node; a nearby major city could incorrectly label an unrelated single track. Version 0.2 uses a 3D spherical KD-tree of **settlement street nodes from all components, including the main network**. For each OSM place node, the closest eligible street node within 250 m determines the associated component, provided a competing component is not within 25 m of that nearest distance. These distances are adjustable (`--place-radius-m`, `--place-ambiguity-m`). Eligible street classes include residential, living_street, unclassified, tertiary, secondary, primary and explicitly accepted pedestrian streets; a pure track or service network cannot earn a name solely through proximity. The exported `assigned_places` preserves place type and distance, and `nearby_places` mirrors the assigned names for backwards-compatible map readers. If no qualifying place is found, the network is displayed as `Netz [ID]`, with a warning if it has no eligible settlement street nodes. The map can optionally show only networks with an assigned centre. An isolated road remains in the output, but is no longer mislabelled as an isolated city.

Closest street **node**, not closest continuous segment or actual city polygon, is a deliberate approximation. Labels can be absent or ambiguous in sparse mapping. A named component is not proof that the entire settlement or its population belongs to it. IDs are local to the particular graph/snapshot/mode, not persistent OSM IDs. No manual blacklists or special-case place names in the algorithm.

## Analysis pipeline

1. Read OSM PBF ways with pyosmium, applying the chosen road filter; connect actual shared OSM node IDs via Union-by-size and path compression. Missing references interrupt a chain and are flagged. Crossings without a shared node are not merged. The graph is undirected; the road profile ignores legal bans on ordinary roads.
2. Sum geodesic segment distances via Haversine in metres. Rank components by total length. Duplicately mapped roads may inflate lengths. For a regional extract the largest component is assumed to be the principal network; for full planet mode use the predefined continental main-network anchors. A small regional extract can have the wrong largest component (e.g. the Wengen local regression clip), so the fixtures test node-to-node connectivity directly rather than relying on that assumption.
3. Classify continental land using global Natural Earth 1:10m land polygons, dissolved and identified by continental reference points including Australia and Chukotka across the date line. If a candidate touches mainland, keep it even if bridged to islands; exclude pure island networks, with uncertain coastal classifications flagged. The approximate land mask causes false positives and negatives near coastlines. Unclassified land-only candidates are hidden by default, optionally shown.
4. Check every original accepted road line against the exact regional coverage polygon (`--coverage`, optional Geofabrik .poly or GeoJSON). If even one line in the candidate touches/crosses/borders the polygon boundary (including holes), exclude the entire component under the default policy; wholly outside carryover ways are also excluded. The degree buffer (default 0.05°) is only a warning for retained candidates, never a reason for exclusion. A regional result cannot prove complete isolation outside the extract.
5. Assign settlement names as described above; export original OSM graph-derived lengths, simplified line geometry (`networks.geojson`), parameters/provenance (`summary.json`), and standalone `map.html` with filters, selection, zoom, exact result geometries and OpenStreetMap links. `--min-km 0` includes all components having segments. Usually a practical minimum length helps reduce single-driveway artefacts.

## New in 0.3: exact extract-boundary correction

With `--coverage`, the default `--boundary-policy exclude` now applies the requested assumption: any accepted road of a candidate that intersects the actual extraction boundary is treated as potentially connected to the outside network and the entire component is excluded. A candidate with a road entirely outside the polygon (complete-way carryover) is excluded as well. This is intentionally a **heuristic assumption, not a proof of an outside road connection**. It is the boundary of the supplied dataset polygon (Geofabrik `.poly`, optionally GeoJSON), which may approximate the legal national border or include a buffer. For the correct analysis, use the matching polygon of your specific data source. Do not equate geographic national borders and an arbitrarily drawn clip polygon.

The intersection test uses raw accepted road-line coordinates, before display simplification. It detects a crossing even when both endpoint nodes are inside a concave boundary or the road crosses a hole in the coverage polygon. It also detects tangent and coincident boundary lines. A network merely approaching the boundary without touching it remains in `networks.geojson`; the existing `near_extract_boundary` warning is preserved for review.

* `networks.geojson` / `map.html` – retained candidates only.
* `excluded_boundary.geojson` – excluded candidates with geometries, `boundary_contact` (`touches` or `outside`) and `exclusion_reason`, for audit. This list is restricted to components that would otherwise qualify as candidates (minimum length and land filter); it does not enumerate all roads crossing a border.
* `summary.json` – count `boundary_excluded`, `boundary_contact_counts`, `boundary_policy`, plus the usual provenance. When `--boundary-policy flag` is explicitly selected, exact contacts stay in the results with warning flags; the excluded file is empty. With no coverage polygon, no exact boundary test can be done, and regional outputs retain a coverage-unknown warning.

To inspect excluded networks on a separate map without graph re-analysis:

```bash
python rerender.py results/switzerland/excluded_boundary.geojson \
  --land data/ne_10m_land.zip --coverage data/switzerland.poly \
  --out results/switzerland/excluded_boundary_map.html
open results/switzerland/excluded_boundary_map.html
```

The algorithm does not automatically connect unrelated endpoints just because they are close. That could incorrectly join overpasses or roads on opposite sides of a river. Short tag gaps and point barrier access rules remain open issues.

## Swiss regression: Wengen, Mürren, Serdena

A new expanded OSM API extraction on 19 December 2026 includes both Wengen exits via Lauterbrunnen and Kleine Scheidegg/Grindelwald, plus Mürren with nearby valleys. The default road profile separates Wengen and Mürren from Lauterbrunnen and Grindelwald, while Serdena remains connected to Isone. The older v0.3 Wengen–Grindelwald route is preserved in `diagnostics/` for comparison. Wengen's direct route contains OSM way 232202179 (track, grade2, smoothness bad); the Kleine Scheidegg route contains way 253525200 (track, grade2, smoothness very_bad). Serdena's former false-positive separation is caused by OSM way 619119809, an unclassified road with access=no; v0.4's road policy retains it. No special treatment of those IDs or names exists in the analyzer.

These are results of compact local regression fixtures, not a countrywide analysis; see TEST_RESULTS.md. In particular, Mürren's road-profile network km are lower than in the motor profile because rough/uncertain tracks no longer count toward length.

## Online background (from 0.1.1)

Leaflet and MapLibre GL JS/Leaflet plugin are embedded in the HTML, with licenses included. The initial background is Natural Earth offline land geometry. Clicking `OSM-Hintergrund (online)` uses the **OpenFreeMap Liberty style** (public OpenStreetMap-derived vector data; no API key). The official volunteer OSM raster tile service is not used. If the online service fails or WebGL is disabled, it returns to the offline map and shows an explicit status; marker and result-line display is independent of the online source. For re-rendering an existing GeoJSON without rerunning the graph:

```bash
python rerender.py results/switzerland/networks.geojson \
  --land data/ne_10m_land.zip --coverage data/switzerland.poly
```

This only updates the map, not the underlying graph, policy or place assignments. Old v0.1 outputs must be reanalysed to benefit from graph and name fixes, v0.2 outputs to benefit from the exact boundary correction, and v0.3 outputs to benefit from the new quality profile. If rerendering a 0.1 file it keeps the original labels and data.

## Tests

```bash
python -m unittest -v
```

Real-life fixtures (Wengen, expanded Bernese Oberland including Mürren, Serdena, Zermatt and Chur) have been downloaded as OSM API XML and converted to compact road-only PBFs. They test the specific connections and name assignment, and must not be interpreted as a complete Swiss analysis. See `TEST_RESULTS.md` for test results and provenance.

## Planet mode (experimental)

```bash
python analyze.py planet-latest.osm.pbf --scope planet \
  --land data/ne_10m_land.zip --min-km 2 --out results/planet
```

Requires a complete planet dump. Multiple reference anchors designate the principal components of continental road systems, including North and South America separately because of the Darién Gap. The full planet run has not been tested; there is no verified global result. The Python ID dictionary, pyosmium location storage, NumPy arrays and SciPy KD-tree use substantial RAM. Union-Find itself is nearly linear, but loading, matching, spatial tests and sorting also have costs. A global practical implementation should use a disk-based node index / C++ and merge shared OSM IDs across overlapping extracts. Independently processing extracts and simply concatenating their candidates is not valid.

## Licenses

See [DATA_LICENSE.md](DATA_LICENSE.md) for detailed data attribution and sources.

* Code: MIT (`LICENSE`). Leaflet 1.9.4 BSD-2-Clause (`assets/LEAFLET-LICENSE.txt`). MapLibre GL JS 5.6.1 and MapLibre GL Leaflet 0.1.3: their original license texts are embedded verbatim in `assets/map.template.html`. MapLibre GL Leaflet has a tiny local null-safe WebGL cleanup modification.
* OSM data, including derived road geometries / compact regional fixtures: © OpenStreetMap contributors, [ODbL 1.0](https://www.openstreetmap.org/copyright). Geofabrik: [download.geofabrik.de](https://download.geofabrik.de/). MIT applies to the program only, not the database.
* Land mask: Natural Earth 1:10m Land, public domain.
* Online background: [OpenFreeMap](https://openfreemap.org/), © OpenMapTiles, © OpenStreetMap contributors; attribution shown on the map.
