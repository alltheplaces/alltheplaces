import importlib
import re
from collections.abc import Callable
from typing import cast

from locations.hours import DAYS_t

_Extractor = Callable[[str, str], list[tuple[list[DAYS_t], str, str]]]


def extract_hours_for_locale(
    locale: str,
    ranges_string: str,
    closed_label: str = "closed",
) -> list[tuple[list[DAYS_t], str, str]]:
    """Dispatch opening hours parsing to ``locations.hours.localized.<lang>``."""
    lang = re.split(r"[-_]", locale.strip().lower(), maxsplit=1)[0]
    if not re.fullmatch(r"[a-z]{2,3}", lang):
        raise ValueError(f"Unsupported locale: {locale!r}")

    module_name = f"{__name__}.{lang}"
    try:
        module = importlib.import_module(module_name)
    except ModuleNotFoundError as exc:
        if exc.name == module_name:
            raise ValueError(f"Unsupported locale: {locale!r}") from exc
        raise

    extractor = cast(_Extractor, module.extract_hours)
    return extractor(ranges_string, closed_label)
