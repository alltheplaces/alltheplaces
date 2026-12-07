import os
from typing import AsyncIterator, Iterable

from geonamescache import GeonamesCache
from scrapy import Spider
from scrapy.http import Request, Response

from locations.categories import Categories, apply_category, apply_yes_no
from locations.dict_parser import DictParser
from locations.geo import country_iseadgg_centroids
from locations.hours import DAYS, OpeningHours
from locations.items import Feature, SocialMedia, set_social_media
from locations.searchable_points import get_searchable_points_path
from locations.structured_data_spider import clean_facebook, clean_instagram

DAY_NAMES = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


class ShimanoSpider(Spider):
    name = "shimano"
    allowed_domains = ["dealerlocator-api-prod.shimano-eu.com"]
    custom_settings = {"ROBOTSTXT_OBEY": False}
    api_url = "https://dealerlocator-api-prod.shimano-eu.com/DealerLocator_API_DealerInfo/API_DL2_PostDealerInfoForGeoPoint?p_api={api}&p_latitude={lat}&p_longitude={lon}&p_range=458&p_countrycode=ALL&p_top=100000"
    radius = 458
    api_categories = {"BIKE": Categories.SHOP_BICYCLE, "FISH": Categories.SHOP_FISHING}

    async def start(self) -> AsyncIterator[Request]:
        iseadgg_dir = os.path.dirname(
            get_searchable_points_path(f"iseadgg/xx_centroids_iseadgg_{self.radius}km_radius.csv")
        )
        valid = {f[:2].upper() for f in os.listdir(iseadgg_dir) if f.endswith(f"_{self.radius}km_radius.csv")}
        countries = [c for c in GeonamesCache().get_countries() if c in valid]
        for api in self.api_categories:
            for lat, lon in country_iseadgg_centroids(countries, self.radius):
                yield Request(self.api_url.format(api=api, lat=lat, lon=lon), meta={"api": api})

    def parse(self, response: Response) -> Iterable[Feature]:
        for feature in response.json():
            item = DictParser.parse(feature)
            item["ref"] = f"{feature['EP1_ID']}-{response.meta['api']}"
            item["name"] = feature["DealerName"]
            if website := item.get("website"):
                website = website.rstrip(".")
                if not website.startswith("http"):
                    if "." in website:
                        website = "https://" + website
                    else:
                        website = None
                if website:
                    item["website"] = website
                else:
                    item.pop("website")
            if item.get("state") and item.get("country") not in ("US", "CA"):
                item.pop("state")

            oh = OpeningHours()
            for day, day_name in zip(DAYS, DAY_NAMES):
                for session in ("Morning", "Afternoon"):
                    opens = feature[f"OpeningHours{day_name}{session}From"]
                    closes = feature[f"OpeningHours{day_name}{session}Until"]
                    if opens and closes and opens != closes:
                        oh.add_range(day, opens, closes)
            item["opening_hours"] = oh

            if feature["Facebook"]:
                facebook = clean_facebook(feature["Facebook"])
                if facebook:
                    set_social_media(item, SocialMedia.FACEBOOK, facebook)
            if feature["Instagram"]:
                instagram = clean_instagram(feature["Instagram"])
                if instagram:
                    set_social_media(item, SocialMedia.INSTAGRAM, instagram)
            if response.meta["api"] == "BIKE":
                if feature["BrandShimanoSteps_YN"] == "Y":
                    apply_yes_no("service:bicycle:ebike_maintenance", item, True)
                if feature["BrandShimanoServiceCenter_YN"] == "Y":
                    apply_yes_no("service:bicycle:repair", item, True)
            apply_category(self.api_categories[response.meta["api"]], item)
            yield item
