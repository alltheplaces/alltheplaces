import re
from typing import Any, Iterable

from scrapy import Spider
from scrapy.http import Response, TextResponse

from locations.categories import Categories, apply_category
from locations.hours import OpeningHours, sanitise_day
from locations.items import Feature


class JimboysTacosUSSpider(Spider):
    name = "jimboys_tacos_us"
    item_attributes = {"brand": "Jimboy's Tacos", "brand_wikidata": "Q6199176"}
    allowed_domains = ["jimboystacos.com"]
    start_urls = ["https://jimboystacos.com/locations/", "https://jimboystacos.com/page-sitemap.xml"]

    def parse(self, response: Response, **kwargs: Any) -> Iterable[Any]:
        for path in sorted(set(re.findall(r"/stores/[a-z0-9-]+/", response.text))):
            yield response.follow(path, callback=self.parse_store)

    def parse_store(self, response: TextResponse) -> Iterable[Feature]:
        item = Feature()
        item["ref"] = response.url.rstrip("/").split("/")[-1]
        item["branch"] = response.xpath("//title/text()").get().removesuffix(" - Jimboy's Tacos")
        item["website"] = response.url
        item["phone"] = response.xpath('//a[starts-with(@href, "tel:")]/text()').get()

        for p in response.css("p.elementor-heading-title"):
            lines = [
                line.strip() for part in p.xpath("./text()").getall() for line in part.splitlines() if line.strip()
            ]
            if not lines or not re.search(r"\b\d{5}$", lines[-1]):
                continue
            if re.fullmatch(r"[A-Z]{2} \d{5}", lines[-1]):
                item["state"], item["postcode"] = lines[-1].split(" ")
                item["city"] = lines[-2]
                item["street_address"] = ", ".join(lines[:-2])
            else:
                match = re.match(r"(.+) ([A-Z]{2}) (\d{5})$", lines[-1])
                item["state"], item["postcode"] = match.group(2), match.group(3)
                head = ", ".join(lines[:-1] + [match.group(1).rstrip(",")])
                item["street_address"], item["city"] = head.rsplit(", ", 1)
            break

        if coords := re.search(r"!2d(-?\d+\.\d+)!3d(-?\d+\.\d+)", response.text):
            item["lon"], item["lat"] = coords.groups()

        oh = OpeningHours()
        headings = [text.strip() for text in response.xpath("//h2//text()").getall() if text.strip()]
        for i, heading in enumerate(headings[:-1]):
            if day := sanitise_day(heading):
                if headings[i + 1].upper() == "CLOSED":
                    oh.set_closed(day)
                else:
                    try:
                        oh.add_range(day, *re.split(r"\s*[-–]\s*", headings[i + 1]), time_format="%I:%M %p")
                    except ValueError:  # Sparks publishes "8:99 AM" for Thursday
                        continue
        item["opening_hours"] = oh

        apply_category(Categories.RESTAURANT, item)
        item["extras"]["cuisine"] = "mexican"

        yield item
