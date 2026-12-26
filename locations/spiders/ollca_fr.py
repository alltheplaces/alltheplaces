from scrapy import Request, Spider
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.hours import DAYS, DAYS_EN, OpeningHours, sanitise_day
from locations.items import Feature


class OllcaFRSpider(Spider):
    name = "ollca_fr"
    allowed_domains = ["cache-api.ollca.com"]

    # Ollca is a marketplace: every shop is an independent merchant, so no brand/operator is set.
    # Category of a shop is its source-designated primaryCategory ("Les Halles" is a location
    # type, never a primary category).
    CATEGORY_MAP = {
        "Poissonnerie": Categories.SHOP_SEAFOOD,
        "Boucherie Charcuterie": Categories.SHOP_BUTCHER,
        "Fromagerie": Categories.SHOP_CHEESE,
        "Primeur": Categories.SHOP_GREENGROCER,
        "Boulangerie Pâtisserie": Categories.SHOP_BAKERY,
        "Chocolaterie Confiserie": Categories.SHOP_CHOCOLATE,
        "Cave": Categories.SHOP_WINE,
        "Traiteur": Categories.SHOP_DELI,
        "Epicerie fine": Categories.SHOP_DELI,
    }

    async def start(self):
        yield Request(
            "https://cache-api.ollca.com/shop-api/v2/public/shop?onlineOnly=true&page=1&size=9999",
            callback=self.parse_shops,
        )

    def parse_shops(self, response: Response):
        data = response.json()
        if data["page"]["totalElements"] > len(data["content"]):
            raise ValueError(f"Result cap hit, increase size parameter: {data['page']}")
        for entry in data["content"]:
            shop = entry["entity"]
            # The shop page URL is resolved by the SEO API, like the web app does.
            yield Request(
                f"https://cache-api.ollca.com/seo-api/v2/public/seo/page/target/{shop['id']}?pageProjectionType=CANONICAL",
                callback=self.parse_shop,
                errback=self.shop_page_error,
                cb_kwargs={"shop": shop},
            )

    def parse_shop(self, response: Response, shop: dict):
        item = self.build_item(shop)
        if canonical := response.json().get("canonical"):
            item["extras"]["reservation:website"] = canonical
        yield item

    def shop_page_error(self, failure):
        yield self.build_item(failure.request.cb_kwargs["shop"])

    def build_item(self, shop: dict) -> Feature:
        props = shop["address"]["properties"]
        item = Feature()
        item["ref"] = shop["id"]
        item["name"] = shop["label"]
        item["street_address"] = props["street"]
        item["postcode"] = props["zipCode"]
        item["city"] = props["city"]
        if phone := props.get("phone"):
            item["phone"] = phone
        if email := props.get("email"):
            item["email"] = email
        item["lon"], item["lat"] = shop["address"]["geometry"]["coordinates"]
        if photos := shop.get("photos"):
            item["image"] = photos[0]["url"]
        # A weekday missing from openingTimes means closed that day.
        if opening_times := shop["openingTimes"]:
            oh = OpeningHours()
            seen = set()
            for day_name, ranges in opening_times.items():
                day = sanitise_day(day_name, DAYS_EN)
                seen.add(day)
                for time_range in ranges:
                    oh.add_range(day, time_range["start"], time_range["end"], time_format="%H:%M:%S")
            for day in set(DAYS) - seen:
                oh.set_closed(day)
            item["opening_hours"] = oh
        if category := self.CATEGORY_MAP.get(shop["primaryCategory"]["label"]):
            apply_category(category, item)
        else:
            self.logger.warning("Unmapped category on %s: %s", shop["label"], shop["primaryCategory"])
        return item
