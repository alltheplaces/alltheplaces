"""
Fill in addr:housenumber and addr:street for features that only have a combined street address.

Runs over finished spider output (GeoJSON and ndgeojson), before the pmtiles and parquet are built.
Features that get values this way are marked with "@addr:parsed_by": "libpostal" and are counted in the
spider's stats file. Does nothing if LIBPOSTAL_DATA_DIR is not set, so PR CI and local runs without the
~1.3 GB libpostal parser data are unaffected.
"""

import json
import os
import re
import sys
from argparse import ArgumentParser
from functools import lru_cache
from pathlib import Path

from locations.pipelines.address_clean_up import is_primarily_cjk

# Components that can appear in a street address line. Anything else (city, postcode, po_box, house, ...)
# means the string isn't a plain street address and the parse is not trusted.
STREET_LINE_COMPONENTS = {"house_number", "road", "unit", "level", "staircase", "entrance"}

PARSED_BY = "libpostal"


@lru_cache(maxsize=1_000_000)
def parse_street_address(street_address: str, country: str | None) -> dict[str, str] | None:
    from libpypostal.parser import parse_address

    if is_primarily_cjk(street_address):
        return None

    components = {}
    for component, values in parse_address(
        street_address, merge_multiple_matches=False, country_code=country.lower() if country else None
    ).items():
        if component.value not in STREET_LINE_COMPONENTS or len(values) != 1:
            return None
        # libpostal lowercases its output, so take the original spelling from the source string
        match = re.search(re.escape(values[0]), street_address, re.IGNORECASE)
        if not match:
            return None
        components[component.value] = match.group(0)

    # "Unit 4/12 Smith Street" parses as house number "Unit 4/12"
    if "road" not in components or " " in components.get("house_number", ""):
        return None

    return {
        key: components[component]
        for component, key in (("house_number", "addr:housenumber"), ("road", "addr:street"), ("unit", "addr:unit"))
        if component in components
    }


def process_feature(feature: dict) -> bool:
    props = feature["properties"]
    street_address = props.get("@addr:street_address")
    if not street_address or props.get("addr:housenumber") or props.get("addr:street"):
        return False
    if not (parsed := parse_street_address(street_address, props.get("addr:country"))):
        return False
    props.update(parsed)
    props["@addr:parsed_by"] = PARSED_BY
    return True


def process_file(path: Path) -> tuple[int, int]:
    """Rewrite a one-feature-per-line GeoJSON or ndgeojson file. Returns (candidates, parsed)."""
    candidates = parsed = 0
    tmp_path = path.with_suffix(path.suffix + ".tmp")
    with path.open(encoding="utf-8") as src, tmp_path.open("w", encoding="utf-8") as dst:
        for line in src:
            if '"@addr:street_address"' in line and '"addr:housenumber"' not in line and '"addr:street"' not in line:
                # GeoJSON feature lines carry the array separator comma
                body = line.strip().strip(",")
                try:
                    feature = json.loads(body)
                except json.JSONDecodeError:
                    # Last line of output from a spider that was killed mid-write
                    feature = None
                if feature:
                    candidates += 1
                    if process_feature(feature):
                        parsed += 1
                        lead = "," if line.lstrip().startswith(",") else ""
                        trail = "," if line.rstrip().endswith(",") else ""
                        line = lead + json.dumps(feature, ensure_ascii=False, separators=(",", ":")) + trail + "\n"
            dst.write(line)
    tmp_path.replace(path)
    return candidates, parsed


def update_stats(stats_path: Path, candidates: int, parsed: int) -> None:
    stats = json.loads(stats_path.read_text()) if stats_path.exists() else {}
    stats["atp/address/libpostal/candidates"] = candidates
    stats["atp/address/libpostal/parsed"] = parsed
    stats_path.write_text(json.dumps(stats, indent=1, sort_keys=True))


def main() -> None:
    ap = ArgumentParser(description=__doc__)
    ap.add_argument("--directory", type=Path, help="Weekly run layout: <name>.geojson and <name>.ndgeojson files")
    ap.add_argument("--stats-directory", type=Path, help="With --directory: where <name>.json stats files are")
    ap.add_argument("--geojson", type=Path)
    ap.add_argument("--ndgeojson", type=Path)
    ap.add_argument("--stats", type=Path, help="Stats file to add atp/address/libpostal/* counts to")
    args = ap.parse_args()

    if not os.environ.get("LIBPOSTAL_DATA_DIR"):
        sys.stderr.write("LIBPOSTAL_DATA_DIR is not set, skipping libpostal address parsing\n")
        return

    jobs = []
    if args.directory:
        for geojson in sorted(args.directory.glob("*.geojson")):
            stats = args.stats_directory / f"{geojson.stem}.json" if args.stats_directory else None
            jobs.append((geojson, geojson.with_suffix(".ndgeojson"), stats))
    else:
        jobs.append((args.geojson, args.ndgeojson, args.stats))

    for geojson, ndgeojson, stats in jobs:
        # Count from the GeoJSON pass; the ndgeojson has the same features
        if geojson and geojson.exists():
            candidates, parsed = process_file(geojson)
        else:
            candidates = parsed = 0
        if ndgeojson and ndgeojson.exists():
            nd_candidates, nd_parsed = process_file(ndgeojson)
            if not (geojson and geojson.exists()):
                candidates, parsed = nd_candidates, nd_parsed
        if stats and candidates:
            update_stats(stats, candidates, parsed)


if __name__ == "__main__":
    main()
