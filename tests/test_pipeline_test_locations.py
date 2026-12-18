from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from scrapy.exceptions import DropItem

from locations.items import Feature
from locations.pipelines.closed import ClosePipeline


@pytest.mark.parametrize(
    "fields",
    [
        {"branch": "Testing - do NOT order"},
        {"name": "Grill'd Testing", "website": "https://example.com/restaurants/hq-testing-staging"},
        {"branch": "HQ [DO NOT ORDER]"},
        {"branch": "Firehouse Subs Lab DO NOT ORDER"},
        {"website": "https://example.com/stores/hq-do-not-order"},
        {"branch": "Bubbas-PreProd"},
        {"website": "https://example.com/restaurants/TEST-STORE/4875"},
    ],
)
def test_drops_internal_locations(fields):
    stats = Mock()
    pipeline = ClosePipeline.from_crawler(SimpleNamespace(stats=stats))

    with pytest.raises(DropItem, match="example-ref"):
        pipeline.process_item(Feature(ref="example-ref", **fields))

    stats.inc_value.assert_called_once_with("atp/test_location_dropped")


@pytest.mark.parametrize(
    "fields",
    [
        {},
        {"name": "COVID Testing"},
        {"branch": "Testwood"},
        {"branch": "Auto Moto Shop -Khobar (closed do not order)"},
        {"name": "Downtown - Do Not Order"},
        {"website": "https://example.com/stores/closed-do-not-order"},
        {"website": "https://preprod.example.com/clinic?next=do-not-order#test-store"},
        {"website": "https://example.com/staging/real-clinic"},
        {"website": "https://[broken/preprod"},
    ],
)
def test_keeps_other_locations(fields):
    stats = Mock()
    pipeline = ClosePipeline.from_crawler(SimpleNamespace(stats=stats))
    item = Feature(**fields)

    assert pipeline.process_item(item) is item
    stats.inc_value.assert_not_called()
