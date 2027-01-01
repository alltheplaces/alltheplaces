from scrapy.utils.spider import DefaultSpider
from scrapy.utils.test import get_crawler

from locations.items import Feature
from locations.pipelines.phone_clean_up import PhoneCleanUpPipeline


def get_objects(phone, country):
    crawler = get_crawler(DefaultSpider)
    crawler.spider = crawler._create_spider()
    return (
        Feature(phone=phone, country=country),
        PhoneCleanUpPipeline(crawler),
        crawler.spider,
    )


def test_phoneword():
    item, pipeline, spider = get_objects("1-800-Flowers", "US")
    pipeline.process_item(item)
    assert item.get("phone") == "+1 800-356-9377"


def test_handle():
    # Switzerland
    item, pipeline, spider = get_objects("0442017500", "CH")
    pipeline.process_item(item)
    assert item.get("phone") == "+41 44 201 75 00"

    # USA
    item, pipeline, spider = get_objects("(248) 446-8015", "US")
    pipeline.process_item(item)
    assert item.get("phone") == "+1 248-446-8015"

    # Belgium
    item, pipeline, spider = get_objects("02/633.17.59", "BE")
    pipeline.process_item(item)
    assert item.get("phone") == "+32 2 633 17 59"

    for key in ["fax", "operator:phone", "operator:fax", "contact:whatsapp"]:
        assert pipeline.is_phone_key(key)
        item, pipeline, spider = get_objects(None, "TR")
        item["extras"] = {key: "+904441442"}
        pipeline.process_item(item)
        assert item["extras"] == {key: "+90 4441442"}


def test_handle_int():
    item, pipeline, spider = get_objects(2484468015, "US")
    pipeline.process_item(item)
    assert item.get("phone") == "+1 248-446-8015"


def test_handle_invalid():
    # 243 is not (yet) assigned in the North American Numbering Plan
    item, pipeline, spider = get_objects("2434577249", "US")
    pipeline.process_item(item)
    assert item.get("phone") == "2434577249"


def test_handle_missing():
    item, pipeline, spider = get_objects(None, "CH")
    item["extras"]["fax"] = None
    pipeline.process_item(item)
    assert item.get("phone") is None
    assert item.get("extras").get("fax") is None


def test_handle_none():
    item, pipeline, spider = get_objects(None, "US")
    pipeline.process_item(item)
    assert item.get("phone") is None


def test_bad_data():
    item, pipeline, spider = get_objects(" ;    ", "CH")
    pipeline.process_item(item)
    assert not item.get("phone")


def test_bad_seperator():
    item, pipeline, spider = get_objects("2484468015 / 2484468016", "US")
    pipeline.process_item(item)
    assert item.get("phone") == "+1 248-446-8015;+1 248-446-8016"

    item, pipeline, spider = get_objects("Fijo: 963034448 / Móvil: 604026467", "ES")
    pipeline.process_item(item)
    assert item.get("phone") == "+34 963 03 44 48;+34 604 02 64 67"


def test_drop_duplicate():
    item, pipeline, spider = get_objects("2484468015; 2484468015", "US")
    pipeline.process_item(item)
    assert item.get("phone") == "+1 248-446-8015"


def test_undefined():
    item, pipeline, spider = get_objects("undefined", "US")
    pipeline.process_item(item)
    assert not item.get("phone")

    item, pipeline, spider = get_objects("+undefinedundefinedundefined", "US")
    pipeline.process_item(item)
    assert not item.get("phone")


def test_no_number():
    item, pipeline, spider = get_objects("None", "US")
    pipeline.process_item(item)
    assert not item.get("phone")

    item, pipeline, spider = get_objects("null", "US")
    pipeline.process_item(item)
    assert not item.get("phone")


def test_all_zeros():
    item, pipeline, spider = get_objects("0000", "US")
    pipeline.process_item(item)
    assert not item.get("phone")

    item, pipeline, spider = get_objects("(000) 000-00-00", "US")
    pipeline.process_item(item)
    assert not item.get("phone")


def test_all_zeros_after_country_code():
    item, pipeline, spider = get_objects("+4800000000", "PL")
    pipeline.process_item(item)
    assert not item.get("phone")


def test_zero_national_number_in_lists_and_extensions():
    for raw, country, expected in [
        ("+4800000000; +80000000000; +4800000001", None, "+800 0000 0000;+4800000001"),
        ("+4800000000;221234567", "PL", "+4800000000;221234567"),
        ("+4800000000;00000000", "PL", ""),
        ("tel:+4800000000;ext=321", "PL", ""),
    ]:
        item, pipeline, spider = get_objects(raw, country)
        pipeline.process_item(item)
        assert item.get("phone") == expected, raw


def test_french_special_rate_numbers_stay_national():
    for raw, country, expected in [
        ("0 820 123 456", "FR", "0 820 12 34 56"),
        ("0800123456", "FR", "0 800 12 34 56"),
        ("0899 12 34 56", "FR", "0 899 12 34 56"),
        ("0809 12 34 56", "FR", "0 809 12 34 56"),
        ("+33 820 12 34 56", "FR", "0 820 12 34 56"),
        ("+33 820 12 34 56", None, "0 820 12 34 56"),
        ("+33 820 12 34 56", "BE", "0 820 12 34 56"),
        ("0 820 12 34 56", "FR", "0 820 12 34 56"),
        ("01 42 68 53 00", "FR", "+33 1 42 68 53 00"),
        ("06 12 34 56 78", "FR", "+33 6 12 34 56 78"),
        ("0800 123 4567", "GB", "+44 800 123 4567"),
    ]:
        item, pipeline, spider = get_objects(raw, country)
        pipeline.process_item(item)
        assert item.get("phone") == expected, raw


def test_french_special_rate_numbers_in_extras_and_lists():
    item, pipeline, spider = get_objects("01 42 68 53 00; 0 820 12 34 56", "FR")
    item["extras"] = {"fax": "0 825 12 34 56", "operator:phone": "0 800 12 34 56", "email": "a@b.fr"}
    pipeline.process_item(item)
    assert item["phone"] == "+33 1 42 68 53 00;0 820 12 34 56"
    assert item["extras"] == {"fax": "0 825 12 34 56", "operator:phone": "0 800 12 34 56", "email": "a@b.fr"}
