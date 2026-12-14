import json

from scrapy.http import Request, TextResponse

from locations.spiders.daito_jp import DaitoJPSpider


def test_branch_working_in_another_branch_is_skipped():
    spider = DaitoJPSpider()
    assert not spider.include_location({"address_name": "大阪府大阪市中央区1-1（○○支店内）"})
    assert spider.include_location({"address_name": "大阪府大阪市中央区1-1"})


def test_parse_omits_branch_working_in_another_branch():
    # Shaped like the live Navitime response: https://pkg.navitime.co.jp/daitobank/api/proxy2/shop/list
    body = {
        "count": {"total": 2, "offset": 0, "limit": 500},
        "items": [
            {
                "code": "0000000031",
                "name": "門田支店",
                "address_name": "会津若松市東千石二丁目1番1号（千石支店内）",
                "coord": {"lat": 37.49, "lon": 139.93},
                "categories": [{"code": "01"}],
            },
            {
                "code": "0000000148",
                "name": "門田出張所",
                "address_name": "会津若松市館馬町2番21号",
                "coord": {"lat": 37.48, "lon": 139.92},
                "categories": [{"code": "01"}],
            },
        ],
    }
    request = Request(DaitoJPSpider.api_endpoint, meta={"offset": 0})
    response = TextResponse(url=request.url, body=json.dumps(body).encode(), request=request, encoding="utf-8")
    refs = [r.cb_kwargs["source_feature"]["code"] for r in DaitoJPSpider().parse(response)]
    assert refs == ["0000000148"]
