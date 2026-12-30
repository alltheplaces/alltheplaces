import pytest

from locations.items import Feature
from locations.storefinders.amazon_locker import AmazonLockerSpider, split_host_name


@pytest.mark.parametrize(
    ("address_line1", "address_line2", "expected"),
    [
        ("Staples", "1129 Riverdale St", "Staples"),
        ("Pride Market", "77 West St", "Pride Market"),
        ("Cumberland Farms 202", "798 CAREW ST", "Cumberland Farms 202"),
        ("Family Dollar - 22398", "300 WEST MANILUS ST.", "Family Dollar - 22398"),
        ("Pizza Pizza", "1717 BANK STREET", "Pizza Pizza"),
        ("STAPLES", "2148 Carling Avenue, Unit #2", "STAPLES"),
        ("STAPLES", "Unit #110 2780 Sweden Way", "STAPLES"),
        ("Tyler market - 4022 Tyler ave, Unit C", "4022 Tyler ave, Unit C", "Tyler market"),
        ("BLAND - 40-25 College Point Blvd", "4025 College Point Boulevard", "BLAND"),
        ("7 eleven - 310 hempstead ave", "310 hempstead ave", "7 eleven"),
        (
            "Circus Circus Hotel, Casino, and Theme Park - 2880 S. Las Vegas Blvd.,",
            "2880 S. Las Vegas Blvd.,",
            "Circus Circus Hotel, Casino, and Theme Park",
        ),
        # Do not move street addresses, unit numbers or other non-host text into located_in.
        ("27 COUNTY LINE RD", "27 COUNTY LINE RD", ""),
        ("3375 GTWY ST", "3375 Gateway St.", ""),
        ("123 street", "55 Pier 4 Boulevard", ""),
        ("14495", "7115 SE POWELL BLVD", ""),
        ("Suite 100", "123 Main St", ""),
        ("Apt 2", "123 Main St", ""),
        ("800 FIFTH AVENUE SERVICES LLC", "800 5th Ave", ""),
        ("Foundry Mall", "Foundry Way", ""),
        (None, "123 Main St", ""),
    ],
)
def test_split_host_name(address_line1, address_line2, expected):
    assert split_host_name(address_line1, address_line2) == expected


def test_post_process_item_moves_host_name_to_located_in():
    spider = AmazonLockerSpider(name="amazon_locker_test")
    feature = {
        "accessPointType": "LOCKER",
        "addressLine1": "Staples",
        "addressLine2": "1129 Riverdale St",
        "addressLine3": " ",
        "storeType": None,
        "stateOrRegion": "MA",
        "isRestricted": False,
        "hasLowerLocker": True,
        "operationalInfo": [{"operationalDayOfWeek": "Monday", "operationalHours": "09:00 - 17:00"}],
    }
    item = Feature(brand="Amazon Locker", brand_wikidata="Q16974764")

    results = list(spider.post_process_item(item, None, feature))

    assert len(results) == 1
    assert results[0]["located_in"] == "Staples"
    assert "located_in_wikidata" not in results[0]
    assert results[0]["street_address"] == "1129 Riverdale St"
    assert results[0]["state"] == "MA"


def test_post_process_item_keeps_brand_wikidata():
    spider = AmazonLockerSpider(name="amazon_locker_test")
    feature = {
        "accessPointType": "LOCKER",
        "addressLine1": "7-Eleven",
        "addressLine2": "1830 Wilbraham Rd",
        "addressLine3": " ",
        "storeType": None,
        "stateOrRegion": "MA",
        "isRestricted": False,
        "hasLowerLocker": True,
        "operationalInfo": [{"operationalDayOfWeek": "Monday", "operationalHours": "09:00 - 17:00"}],
    }
    item = Feature(brand="Amazon Locker", brand_wikidata="Q16974764")

    results = list(spider.post_process_item(item, None, feature))

    assert len(results) == 1
    assert results[0]["located_in"] == "7-Eleven"
    assert results[0]["located_in_wikidata"] == "Q259340"
    assert results[0]["street_address"] == "1830 Wilbraham Rd"
