import pytest

from locations.items import Feature
from locations.spiders.speed_queen import SpeedQueenSpider


@pytest.mark.parametrize(
    "phone, expected",
    [
        ("(033) + 373275514", "+33373275514"),
        ("(033)+ 7 49 46 86 13", "+337 49 46 86 13"),
        ("+33251053227", "+33251053227"),
        ("0618797624", "0618797624"),
    ],
)
def test_french_phone_prefix(phone, expected):
    item = Feature(phone=phone)
    result = next(SpeedQueenSpider().parse_item(item, {"uniquekey": "1", "country": "France"}))
    assert result["phone"] == expected
