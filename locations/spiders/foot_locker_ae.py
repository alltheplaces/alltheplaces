from locations.playwright_spider import PlaywrightSpider
from locations.settings import DEFAULT_PLAYWRIGHT_SETTINGS
from locations.spiders.foot_locker_sa import FootLockerSASpider
from locations.user_agents import BROWSER_DEFAULT


class FootLockerAESpider(FootLockerSASpider, PlaywrightSpider):
    name = "foot_locker_ae"
    allowed_domains = ["www.footlocker.ae"]
    start_urls = [
        "https://www.footlocker.ae/rest/are_en/V1/storeLocator/search?searchCriteria%5Bfilter_groups%5D%5B0%5D%5Bfilters%5D%5B0%5D%5Bfield%5D=status&searchCriteria%5Bfilter_groups%5D%5B0%5D%5Bfilters%5D%5B0%5D%5Bvalue%5D=1"
    ]
    custom_settings = DEFAULT_PLAYWRIGHT_SETTINGS | {"USER_AGENT": BROWSER_DEFAULT}
