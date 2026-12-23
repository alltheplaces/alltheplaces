import json

from scrapy.http import TextResponse

from locations.spiders.golden_goose import GoldenGooseSpider


def response(url, stores):
    return TextResponse(url, body=json.dumps({"stores": stores}).encode(), encoding="utf-8")


def test_french_links_keep_stores_missing_from_local_feed():
    spider = GoldenGooseSpider()
    url = next(url for url in spider.start_urls if url.endswith("country=FR"))
    stores = [
        {"ID": key, "name": "GGDB Paris", "countryCode": "FR", "storeDetailsLink": f"/us/en/stores/paris/{key}"}
        for key in ("8", "290")
    ]
    (request,) = spider.parse(response(url, stores))
    local = [{"ID": "8", "storeDetailsLink": "/fr/fr/stores/paris/8"}]
    items = request.callback(response(request.url, local), **request.cb_kwargs)
    assert [item["website"] for item in items] == [
        "https://www.goldengoose.com/fr/fr/stores/paris/8",
        "https://www.goldengoose.com/us/en/stores/paris/290",
    ]
