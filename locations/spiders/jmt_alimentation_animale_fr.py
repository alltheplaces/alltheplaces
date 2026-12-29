from scrapy.http import Request, TextResponse

from locations.categories import Categories, apply_category
from locations.hours import DAYS, DAYS_FR, OpeningHours, sanitise_day
from locations.items import Feature
from locations.pipelines.address_clean_up import merge_address_lines
from locations.storefinders.algolia import AlgoliaSpider


class JmtAlimentationAnimaleFRSpider(AlgoliaSpider):
    name = "jmt_alimentation_animale_fr"
    item_attributes = {"brand": "JMT Alimentation Animale", "brand_wikidata": "Q127433434"}
    app_id = "K5W08GV09M"
    api_key = "af9369c695b3a8e29a50691ca643b885"
    index_name = "jmt_shops"
    referer = "https://jmt-alimentation-animale.com/magasins/"

    def parse(self, response: TextResponse):
        result = response.json()["results"][0]
        for hit in result["hits"]:
            contact = hit["contact"]
            item = Feature(
                ref=hit["objectID"],
                branch=hit["title"].removeprefix("JMT "),
                website=hit["url"],
                street_address=merge_address_lines([contact["lieu_dit"], contact["adresse"]]),
                postcode=contact["cp"],
                city=contact["ville"],
                email=contact["email"],
                lat=hit["_geoloc"]["lat"],
                lon=hit["_geoloc"]["lng"],
            )
            if contact["phone"]:
                item["phone"] = contact["phone"]
            if (hit["featured_img"] or {}).get("full"):
                item["image"] = hit["featured_img"]["full"]
            apply_category(Categories.SHOP_PET, item)
            yield Request(hit["url"], callback=self.parse_store, cb_kwargs={"item": item})
        if result["page"] + 1 < result["nbPages"]:
            yield self._make_request(result["page"] + 1)

    def parse_store(self, response: TextResponse, item: Feature):
        oh = OpeningHours()
        seen = set()
        for row in response.css("table.block-about-hours tr"):
            cells = [cell.strip() for cell in row.css("td::text").getall() if cell.strip()]
            if not cells:
                continue
            day = sanitise_day(cells[0], DAYS_FR)
            seen.add(day)
            for cell in cells[1:]:
                start, end = cell.split(" - ")
                oh.add_range(day, start, end)
        if seen:
            for day in DAYS:
                if day not in seen:
                    oh.set_closed(day)
            item["opening_hours"] = oh
        yield item
