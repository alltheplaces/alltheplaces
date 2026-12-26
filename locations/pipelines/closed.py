import re
from urllib.parse import urlsplit

from scrapy.crawler import Crawler
from scrapy.exceptions import DropItem

from locations.items import Feature

# A real branch can also say "do not order" when it closes.
TEST_LOCATION_LABEL = re.compile(
    r"\b(?:preprod|test[\s-]+store|testing[\s-]+staging|(?:hq|lab|testing)[\s\[-]+do[\s-]+not[\s-]+order)\b",
    re.I,
)


def _is_test_location(item: Feature) -> bool:
    if any(TEST_LOCATION_LABEL.search(str(item.get(key) or "")) for key in ("name", "branch")):
        return True

    website = str(item.get("website") or "")
    if TEST_LOCATION_LABEL.search(website):
        try:
            return bool(TEST_LOCATION_LABEL.search(urlsplit(website).path))
        except ValueError:
            return False

    return False


class ClosePipeline:
    crawler: Crawler

    closed_labels = ["closed", "coming soon"]

    def __init__(self, crawler: Crawler):
        self.crawler = crawler

    @classmethod
    def from_crawler(cls, crawler: Crawler):
        return cls(crawler)

    def process_item(self, item: Feature) -> Feature:
        if _is_test_location(item):
            if self.crawler.stats:
                self.crawler.stats.inc_value("atp/test_location_dropped")
            raise DropItem(f"Internal test location ({item.get('ref')})")

        # Skip when we know a feature is closed
        if item["extras"].get("end_date"):
            if self.crawler.stats:
                self.crawler.stats.inc_value("atp/closed_poi")
            return item

        if name := item.get("name"):
            for label in self.closed_labels:
                if label in str(name).lower():
                    self.crawler.spider.logger.warning(  # ty: ignore[missing-union-attribute]
                        f'Found {label} in {name} ({item.get("ref")})'
                    )
                    if self.crawler.stats:
                        self.crawler.stats.inc_value("atp/closed_check")
                    break

        return item
