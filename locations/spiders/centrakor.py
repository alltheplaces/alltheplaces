import json
from typing import AsyncIterator, Iterator

from scrapy import Spider
from scrapy.http import Request, Response

from locations.categories import Categories, apply_category
from locations.hours import DAYS, OpeningHours
from locations.items import Feature


class CentrakorSpider(Spider):
    name = "centrakor"
    # name kept static: the NSI entry only covers FR + French overseas, not BE/ES stores
    item_attributes = {"brand": "Centrakor", "brand_wikidata": "Q64079345", "name": "Centrakor"}

    graphql_url = "https://www.centrakor.com/graphql"
    query = """
        query SearchNearestStores($latitude: Float!, $longitude: Float!, $page: Int!) {
          SearchNearestStores(input: {latitude: $latitude, longitude: $longitude, page: $page}) {
            storesFound {
              externalID
              path
              name
              coverURL
              address { line_1 city postal_code country }
              position { latitude longitude }
              phone { number }
              email { value }
              timeranges { weekDay openingTime closingTime }
            }
            pagination { isLastPage }
          }
        }
    """

    async def start(self) -> AsyncIterator[Request]:
        yield self.page_request(1)

    def page_request(self, page: int) -> Request:
        payload = {"query": self.query, "variables": {"latitude": 46.6, "longitude": 2.5, "page": page}}
        return Request(
            url=self.graphql_url,
            method="POST",
            body=json.dumps(payload),
            headers={"Content-Type": "application/json"},
            meta={"page": page},
        )

    def parse(self, response: Response) -> Iterator[Feature | Request]:
        result = json.loads(response.text)["data"]["SearchNearestStores"]
        for store in result["storesFound"]:
            item = Feature()
            item["ref"] = store["externalID"]
            branch = store["name"].strip()
            for prefix in ("Centrakor / ", "Centrakor ", "CENTRAKOR "):
                # Some franchisees submit their store's name in all caps
                if branch.startswith(prefix):
                    branch = branch[len(prefix) :]
                    break
            item["branch"] = branch
            item["street_address"] = store["address"]["line_1"]
            item["city"] = store["address"]["city"]
            item["postcode"] = store["address"]["postal_code"]
            item["country"] = store["address"]["country"]
            item["lat"] = store["position"]["latitude"]
            item["lon"] = store["position"]["longitude"]
            item["phone"] = store["phone"]["number"]
            email = store["email"]["value"]
            if email not in ("adv.site@centrakor.com", "support.achat@cid-sa.com"):
                # Corporate/regional-office addresses shared across many stores, not location-specific
                item["email"] = email
            item["website"] = response.urljoin(store["path"])
            if store["coverURL"]:
                item["image"] = store["coverURL"]
            oh = OpeningHours()
            for timerange in store["timeranges"]:
                oh.add_range(DAYS[timerange["weekDay"] - 1], timerange["openingTime"], timerange["closingTime"])
            item["opening_hours"] = oh
            apply_category(Categories.SHOP_INTERIOR_DECORATION, item)
            yield item
        if not result["pagination"]["isLastPage"]:
            yield self.page_request(response.meta["page"] + 1)
