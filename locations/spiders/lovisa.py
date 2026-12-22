from phonenumbers import country_code_for_region, parse
from scrapy import Spider

from locations.country_utils import CountryUtils
from locations.dict_parser import DictParser
from locations.pipelines.address_clean_up import clean_address


class LovisaSpider(Spider):
    name = "lovisa"
    item_attributes = {"brand": "Lovisa", "brand_wikidata": "Q106298409"}
    allowed_domains = ["lovisa-stores.herokuapp.com"]
    start_urls = ["https://lovisa-stores.herokuapp.com/all-stores"]
    custom_settings = {"ROBOTSTXT_OBEY": False}  # HTTP 500 error for robots.txt

    def parse(self, response):
        country_utils = CountryUtils()
        for location in response.json()["stores"]:
            item = DictParser.parse(location)
            item["ref"] = str(location.get("branch", location.get("_id")))
            item["branch"] = location["shop_name"]
            item["street_address"] = clean_address([location.get("address1"), location.get("address2")])
            item.pop("website")  # websites are generally just malls, not individual stores within
            # The country name is more often right than country_code, e.g. "NETHERLANDS" with code "NE"
            if country := country_utils.to_iso_alpha2_country_code(location.get("country") or ""):
                if country in ("AU", "NZ", "ZA") and item.get("postcode"):
                    item["postcode"] = str(item["postcode"]).zfill(4)
                item["country"] = country
                # Some stores have another country's number, e.g. a Metz store with a Mexican store's number
                phone = item.get("phone") or ""
                if phone.startswith("+") and parse(phone).country_code != country_code_for_region(country):
                    item["phone"] = None
            yield item
