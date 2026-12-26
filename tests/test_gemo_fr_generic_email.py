from locations.items import Feature
from locations.spiders.gemo_fr import GemoFRSpider


def test_generic_email_dropped():
    item = Feature()
    item["email"] = "support@almapay.com"
    results = list(GemoFRSpider().post_process_item(item, None, {}))
    assert len(results) == 1
    assert results[0].get("email") is None
