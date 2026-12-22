"""
Fill in addr:housenumber and addr:street for features that only have a combined street address.

Runs over finished spider output (GeoJSON and ndgeojson), before the pmtiles and parquet are built.
Features that get values this way are marked with "@addr:parsed_by": "addressparser" and are counted in the
spider's stats file. Does nothing if ADDRESSPARSER_DATA_DIR is not set, so PR CI and local runs without the
address parser model are unaffected.
"""

import json
import os
import sys
from argparse import ArgumentParser
from functools import lru_cache
from pathlib import Path

from locations.pipelines.address_clean_up import is_primarily_cjk

# Components that can appear in a street address line. Anything else (city, postcode, ...) means the string
# isn't a plain street address and the parse is not trusted.
STREET_LINE_COMPONENTS = {"house_number", "street", "unit"}

PARSED_BY = "addressparser"


@lru_cache(maxsize=1)
def get_parser():
    from addressparser_native import Parser

    return Parser(os.path.join(os.environ["ADDRESSPARSER_DATA_DIR"], "model.bin"))


@lru_cache(maxsize=1_000_000)
def parse_street_address(street_address: str) -> dict[str, str] | None:
    if is_primarily_cjk(street_address):
        return None

    components = {}
    for label, value in get_parser().parse(street_address):
        if label not in STREET_LINE_COMPONENTS or label in components:
            return None
        components[label] = value

    # "Unit 4/12 Smith Street" parses as house number "Unit 4/12"
    if "street" not in components or " " in components.get("house_number", ""):
        return None

    return {
        key: components[label]
        for label, key in (("house_number", "addr:housenumber"), ("street", "addr:street"), ("unit", "addr:unit"))
        if label in components
    }


def process_feature(feature: dict) -> bool:
    props = feature["properties"]
    street_address = props.get("@addr:street_address")
    if not street_address or props.get("addr:housenumber") or props.get("addr:street"):
        return False
    if not (parsed := parse_street_address(street_address)):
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
    stats["atp/address/addressparser/candidates"] = candidates
    stats["atp/address/addressparser/parsed"] = parsed
    stats_path.write_text(json.dumps(stats, indent=1, sort_keys=True))


def main() -> None:
    ap = ArgumentParser(description=__doc__)
    ap.add_argument("--directory", type=Path, help="Weekly run layout: <name>.geojson and <name>.ndgeojson files")
    ap.add_argument("--stats-directory", type=Path, help="With --directory: where <name>.json stats files are")
    ap.add_argument("--geojson", type=Path)
    ap.add_argument("--ndgeojson", type=Path)
    ap.add_argument("--stats", type=Path, help="Stats file to add atp/address/addressparser/* counts to")
    args = ap.parse_args()

    if not os.environ.get("ADDRESSPARSER_DATA_DIR"):
        sys.stderr.write("ADDRESSPARSER_DATA_DIR is not set, skipping address parsing\n")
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
