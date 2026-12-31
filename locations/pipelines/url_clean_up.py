from urllib.parse import urlsplit, urlunsplit

import idna

from locations.items import Feature


def decode_punycode_url(url: str) -> str:
    try:
        parts = urlsplit(url)
    except ValueError:
        return url

    if parts.scheme.lower() not in ("http", "https") or not parts.netloc:
        return url

    userinfo, at, hostport = parts.netloc.rpartition("@")
    if hostport.startswith("["):
        return url

    host, colon, port = hostport.partition(":")
    if not any(label.lower().startswith("xn--") for label in host.split(".")):
        return url

    try:
        decoded_host = idna.decode(host)
    except idna.IDNAError:
        return url

    new_netloc = f"{userinfo}{at}{decoded_host}{colon}{port}"
    return urlunsplit((parts.scheme, new_netloc, parts.path, parts.query, parts.fragment))


class URLCleanUpPipeline:
    url_keys = ("website", "image")

    def process_item(self, item: Feature) -> Feature:
        for key in self.url_keys:
            if isinstance(url := item.get(key), str):
                decoded = decode_punycode_url(url)
                if decoded != url:
                    item[key] = decoded

        return item
