import pytest
from scrapy.utils.spider import DefaultSpider
from scrapy.utils.test import get_crawler

from locations.items import Feature
from locations.pipelines.check_item_properties import CheckItemPropertiesPipeline
from locations.pipelines.url_clean_up import URLCleanUpPipeline


@pytest.mark.parametrize(
    ("raw_url", "expected_url"),
    [
        ("https://www.xn--nni-hoa.ch/", "https://www.nüni.ch/"),
        ("https://xn--mnchen-3ya.de", "https://münchen.de"),
        ("http://www.xn--strae-oqa.de/kontakt", "http://www.straße.de/kontakt"),
        ("https://xn--80aafj2axd.xn--p1ai/", "https://авокадо.рф/"),
        ("https://WWW.XN--NNI-HOA.CH/Store", "https://www.nüni.ch/Store"),
        (
            "https://user:pass@www.xn--nni-hoa.ch:8443/xn--nni-hoa?q=xn--mnchen-3ya.de#top",
            "https://user:pass@www.nüni.ch:8443/xn--nni-hoa?q=xn--mnchen-3ya.de#top",
        ),
        ("https://bücher.xn--p1ai/", "https://bücher.рф/"),
        ("https://www.xn--nni-hoa.ch./", "https://www.nüni.ch./"),
    ],
)
def test_punycode_decoded(raw_url: str, expected_url: str):
    pl = URLCleanUpPipeline()
    for field in ("website", "image"):
        item = Feature({field: raw_url})
        pl.process_item(item)
        assert item[field] == expected_url


@pytest.mark.parametrize(
    "unchanged_url",
    [
        "https://www.example.org/foo/bar",
        "https://www.höfner-markt.ch/",
        "https://www.example.org/xn--nni-hoa?host=xn--mnchen-3ya.de",
        "https://[::1]:8080/store",
        "https://[::1/malformed",
        "ftp://xn--mnchen-3ya.de/file",
        "mailto:test@xn--mnchen-3ya.de",
        "https://xn--.example.com/",
        "https://xn--invalid!!!.com/",
        "",
    ],
)
def test_unchanged_urls(unchanged_url: str):
    pl = URLCleanUpPipeline()
    for field in ("website", "image"):
        item = Feature({field: unchanged_url})
        pl.process_item(item)
        assert item[field] == unchanged_url


def test_missing_and_non_string_fields():
    pl = URLCleanUpPipeline()

    empty = Feature()
    pl.process_item(empty)
    assert "website" not in empty
    assert "image" not in empty

    non_str = Feature(website=123, image=None)
    pl.process_item(non_str)
    assert non_str["website"] == 123
    assert non_str["image"] is None


def test_decoded_url_passes_check_item_properties():
    crawler = get_crawler(DefaultSpider)
    crawler.spider = crawler._create_spider()
    url_pipeline = URLCleanUpPipeline()
    check_pipeline = CheckItemPropertiesPipeline(crawler)

    item = Feature(
        website="https://www.xn--nni-hoa.ch/stores",
        image="https://xn--mnchen-3ya.de/photo.jpg",
    )
    url_pipeline.process_item(item)
    check_pipeline.process_item(item)

    assert item["website"] == "https://www.nüni.ch/stores"
    assert item["image"] == "https://münchen.de/photo.jpg"
    assert not crawler.stats.get_value("atp/field/website/invalid")
    assert not crawler.stats.get_value("atp/field/image/invalid")

    bad_item = Feature(website="https://xn--.example.com/")
    url_pipeline.process_item(bad_item)
    check_pipeline.process_item(bad_item)
    assert bad_item["website"] == "https://xn--.example.com/"
    assert crawler.stats.get_value("atp/field/website/invalid") == 1
