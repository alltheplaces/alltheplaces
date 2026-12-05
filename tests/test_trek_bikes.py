import pytest
from scrapy.http import HtmlResponse

from locations.spiders.trek_bikes import TrekBikesSpider

STORE_HTML = """
<script type="text/javascript">
var storeDescription = 'Trek Store';
var storelatitude = '43.29';
var storelongitude = '5.37';
var storeaddressline1 = '1 Example Street';
var storeaddresstown = 'Marseille';
var storeaddresspostalCode = '13001';
var storeaddresscountryname = '{country}';
</script>
{link}
"""


def parse_website(country: str, link: str = "") -> tuple[str, str]:
    url = "https://www.trekbikes.com/us/en_US/retail/marseille/"
    body = STORE_HTML.replace("{country}", country).replace("{link}", link)
    (item,) = TrekBikesSpider().parse_store(HtmlResponse(url=url, body=body, encoding="utf-8"))
    return item["ref"], item["website"]


@pytest.mark.parametrize("country", ["France", "FR"])
def test_french_store_website(country):
    assert parse_website(country) == (
        "https://www.trekbikes.com/us/en_US/retail/marseille/",
        "https://www.trekbikes.com/fr/fr_FR/retail/marseille/",
    )


def test_other_store_website():
    assert parse_website("United States")[1] == "https://www.trekbikes.com/us/en_US/retail/marseille/"


def test_retailer_website():
    link = '<a href="https://example.com/">Retailer website</a>'
    assert parse_website("France", link)[1] == "https://example.com/"
