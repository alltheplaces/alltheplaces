import json
import sys
import urllib.request

from scrapy.spiderloader import SpiderLoader
from scrapy.utils.project import get_project_settings

LATEST_URL = "https://alltheplaces-data.openaddresses.io/runs/latest.json"


def previous_durations() -> dict[str, float]:
    try:
        with urllib.request.urlopen(LATEST_URL, timeout=30) as response:
            stats_url = json.load(response)["stats_url"]
        with urllib.request.urlopen(stats_url, timeout=60) as response:
            return {r["spider"]: r.get("elapsed_time") or 0 for r in json.load(response)["results"]}
    except (OSError, ValueError, KeyError):
        sys.stderr.write("Couldn't read previous run durations, using alphabetical order\n")
        return {}


def longest_first(spiders: list[str], durations: dict[str, float]) -> list[str]:
    # Starting the slowest spiders first keeps them from becoming a long single-spider tail at the end of the run.
    return sorted(spiders, key=lambda spider: (-durations.get(spider, 0), spider))


def main() -> None:
    loader = SpiderLoader.from_settings(get_project_settings())
    for spider in longest_first(loader.list(), previous_durations()):
        sys.stdout.write(f"{spider} {loader.load(spider).__module__}\n")


if __name__ == "__main__":
    main()
