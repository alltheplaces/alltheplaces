from locations.exporters.geojson import iter_spider_classes_in_modules
from locations.items import Feature
from locations.spiders.satsudora_jp import SatsudoraJPSpider


def test_all_spiders_importable():
    """Ensure all spider modules can be imported without errors.

    This catches broken cross-spider dependencies, e.g. when a spider
    is removed but another spider still imports from it.
    """
    spiders = list(iter_spider_classes_in_modules())
    assert len(spiders) > 0


def test_satsudora_classification_and_services():
    spider = SatsudoraJPSpider()
    chemist = {
        "openStatus": "IS_ALREADY_OPEN",
        "nameKanji": "サツドラ 中標津東店",
        "nameKana": "",
        "storeCode": "store-nakashibetsuhigashi",
        "checkBoxLabel": {
            "checkBoxLabel": {
                "items": [
                    {"label": "ドラッグストア", "checked": True},
                    {"label": "免税対応店", "checked": True},
                ]
            }
        },
    }
    (item,) = spider.post_process_item(Feature(), None, chemist)
    assert item["extras"]["shop"] == "chemist"
    assert item["extras"]["duty_free"] == "yes"
    assert item["branch"] == "中標津東店"
    assert item["country"] == "JP"

    cms_item_values = [
        {
            "content": {
                "checkBoxComposite": {
                    "keyword": "shop_service",
                    "items": [
                        {"text": "第一類医薬品（於 併設調剤薬局）", "checked": True},
                        {"text": "駐車場", "checked": True},
                        {"text": "手ぶら便対応※道内定額配送サービス", "checked": True},
                        {"text": "コピー機", "checked": True},
                    ],
                }
            }
        },
        {
            "content": {
                "checkBoxComposite": {
                    "keyword": "goods",
                    "items": [
                        {"text": "酒", "checked": True},
                        {"text": "タバコ", "checked": True},
                    ],
                }
            }
        },
    ]
    (item,) = spider.post_process_detail(item, None, chemist, cms_item_values)
    assert item["extras"]["dispensing"] == "yes"
    assert item["extras"]["parking"] == "yes"
    assert item["extras"]["delivery"] == "yes"
    assert item["extras"]["service:copy"] == "yes"
    assert item["extras"]["sells:alcohol"] == "yes"
    assert item["extras"]["sells:tobacco"] == "yes"

    pharmacy = dict(chemist)
    pharmacy["nameKanji"] = "サツドラ岩見沢６条店"
    pharmacy["storeCode"] = "store-iwamizawa6jo"
    pharmacy["checkBoxLabel"] = {
        "checkBoxLabel": {
            "items": [
                {"label": "ドラッグストア", "checked": False},
                {"label": "調剤薬局", "checked": True},
            ]
        }
    }
    (item,) = spider.post_process_item(Feature(), None, pharmacy)
    assert item["extras"]["amenity"] == "pharmacy"

    pharmacy_services = [
        {
            "content": {
                "checkBoxComposite": {
                    "keyword": "pharmacy_service",
                    "items": [
                        {"text": "駐車場", "checked": True},
                        {"text": "車椅子での来店", "checked": True},
                        {"text": "在宅訪問", "checked": True},
                    ],
                }
            }
        }
    ]
    (item,) = spider.post_process_detail(item, None, pharmacy, pharmacy_services)
    assert item["extras"]["parking"] == "yes"
    assert item["extras"]["wheelchair"] == "yes"
    assert item["extras"]["delivery"] == "yes"
