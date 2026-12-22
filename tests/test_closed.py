from datetime import datetime

from locations.items import Feature, set_closed, set_planned


def test_unknown():
    item = Feature()
    set_closed(item)
    assert item["extras"]["end_date"]
    assert item["extras"]["end_date"] == "yes"


def test_date():
    item = Feature()
    set_closed(item, datetime(2023, 12, 31))
    assert item["extras"]["end_date"]
    assert item["extras"]["end_date"] == "2023-12-31"


def test_planned_unknown():
    item = Feature()
    set_planned(item)
    assert item["extras"]["opening_date"] == "yes"


def test_planned_date():
    item = Feature()
    set_planned(item, datetime(2027, 3, 1))
    assert item["extras"]["opening_date"] == "2027-03-01"
