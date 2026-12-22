from typing import Iterator

from scrapy.http import JsonRequest, Response
from scrapy.spiders import Spider

from locations.categories import Categories, apply_category
from locations.dict_parser import DictParser
from locations.spiders.central_england_cooperative import set_operator


class StonegateGBSpider(Spider):
    name = "stonegate_gb"
    STONEGATE = {"brand": "Stonegate", "brand_wikidata": "Q7619176"}

    brands = {
        "www.feverbars.co.uk": {"brand": "Fever", "cat": Categories.NIGHTCLUB},
        "www.zincclubs.co.uk": {"brand": "Zinc Clubs", "cat": Categories.NIGHTCLUB},
        "www.walkaboutbars.co.uk": {"brand": "Walkabout", "brand_wikidata": "Q7962149", "cat": Categories.PUB},
        "www.beatone.co.uk": {"brand": "Be At One", "brand_wikidata": "Q110016786", "cat": Categories.BAR},
        "www.popworldparty.co.uk": {"brand": "Popworld", "cat": Categories.NIGHTCLUB},
        "www.slugandlettuce.co.uk": {"brand": "Slug and Lettuce", "brand_wikidata": "Q7542224"},
        "www.crafted-social.co.uk": {"brand": "Crafted Social"},
        "www.socialpubandkitchen.co.uk": {"brand": "Social Pub & Kitchen"},
        # "www.pubsmiths.co.uk": {"brand": "Pubsmiths"},
        # "www.thechaptercollection.co.uk": {"brand", "The Chapter Collection"},
        "www.greatukpubs.co.uk": {"brand": "Great UK Pubs"},
        "www.craftunionpubs.com": {"brand": "Craft Union", "brand_wikidata": "Q124956771"},
        # "www.rosiesclubs.co.uk": {"brand": "Rosies Clubs"},
        "www.heritagepubs.co.uk": {"brand": "Heritage Pubs"},
    }

    def make_request(self, page: int) -> JsonRequest:
        return JsonRequest(
            url="https://search.24social.io/multi_search",
            data={
                "searches": [
                    {
                        "collection": "0VzKJgPbwtrMiQJ8zPdj:production:place",
                        "q": "*",
                        "query_by": "name",
                        "per_page": 250,
                        "page": f"{page}",
                    }
                ]
            },
            method="POST",
            headers={"X-TYPESENSE-API-KEY": "eywB1GhZN2pcaggw9Xxemuo4NpcyaEC8"},
            cb_kwargs={"page": page},
        )

    async def start(self):
        yield self.make_request(1)

    def parse(self, response: Response, page: int) -> Iterator[JsonRequest]:
        if json_data := response.json().get("results")[0]["hits"]:
            for location in json_data:  # response.json().get("results")[0].get("hits"):
                location.update(location.pop("document"))
                item = DictParser.parse(location)
                item["city"] = location.get("address").get("cityOrTown")
                item["state"] = location.get("address").get("county")
                item["website"] = location.get("venueHref")
                item["lat"], item["lon"] = location.get("_geoloc")
                set_operator(self.STONEGATE, item)
                apply_category(Categories.PUB, item)
                for key, brand in self.brands.items():
                    if key in item["website"]:
                        item["brand"] = brand["brand"]

                        if wikidata := brand.get("brand_wikidata"):
                            item["brand_wikidata"] = wikidata

                        if cat := brand.get("cat"):
                            apply_category(cat, item)

                        break
                yield item
            yield self.make_request(page + 1)
