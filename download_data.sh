#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p data
get(){ local url=$1 file=$2; curl --fail --location --retry 2 "$url" -o "$file.part"; mv "$file.part" "$file"; }
if [[ "${1:-alaska}" == land || ! -s data/ne_10m_land.zip ]]; then
  get https://naturalearth.s3.amazonaws.com/10m_physical/ne_10m_land.zip data/ne_10m_land.zip
fi
case "${1:-alaska}" in
  canada) get https://download.geofabrik.de/north-america/canada-latest.osm.pbf data/canada.osm.pbf; get https://download.geofabrik.de/north-america/canada.poly data/canada.poly ;;
  alaska) get https://download.geofabrik.de/north-america/us/alaska-latest.osm.pbf data/alaska.osm.pbf; get https://download.geofabrik.de/north-america/us/alaska.poly data/alaska.poly ;;
  liechtenstein) get https://download.geofabrik.de/europe/liechtenstein/liechtenstein-latest.osm.pbf data/liechtenstein.osm.pbf; get https://download.geofabrik.de/europe/liechtenstein/liechtenstein.poly data/liechtenstein.poly ;;
  switzerland) get https://download.geofabrik.de/europe/switzerland-latest.osm.pbf data/switzerland.osm.pbf; get https://download.geofabrik.de/europe/switzerland.poly data/switzerland.poly ;;
  peru) get https://download.geofabrik.de/south-america/peru-latest.osm.pbf data/peru.osm.pbf; get https://download.geofabrik.de/south-america/peru.poly data/peru.poly ;;
  siberia) get https://download.geofabrik.de/russia/siberian-fed-district-latest.osm.pbf data/siberia.osm.pbf; get https://download.geofabrik.de/russia/siberian-fed-district.poly data/siberia.poly ;;
  far-east) get https://download.geofabrik.de/russia/far-eastern-fed-district-latest.osm.pbf data/far-east.osm.pbf; get https://download.geofabrik.de/russia/far-eastern-fed-district.poly data/far-east.poly ;;
  land) ;;
  *) echo 'Usage: download_data.sh [alaska|canada|liechtenstein|switzerland|peru|siberia|far-east|land]' >&2; exit 2;;
esac
