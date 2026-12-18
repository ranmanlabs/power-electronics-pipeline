"""Mouser Search API v1, used to cross-check stock and price of a chosen part by its manufacturer part number.
Mouser's keyword search returns few parameters, so it is not used to find candidates."""
import os
import re

from . import Cache, Product, VendorError
from .http import request

BASE = "https://api.mouser.com/api/v1"


class Mouser:
    name = "Mouser"

    def __init__(self, offline=False):
        self.key = os.environ.get("MOUSER_API_KEY", "")
        self.cache = Cache("mouser", offline=offline)
        self.offline = offline

    @property
    def configured(self):
        return bool(self.key)

    def by_mpn(self, mpn):
        raw = self.cache.get({"mpn": mpn})
        if raw is None:
            if self.offline or not self.configured:
                return []
            raw = request("POST", BASE + "/search/partnumber?apiKey=" + self.key,
                          body={"SearchByPartRequest": {"mouserPartNumber": mpn, "partSearchOptions": "Exact"}})
            if raw.get("Errors"):
                raise VendorError("Mouser: " + "; ".join(e.get("Message", "") for e in raw["Errors"]))
            self.cache.put({"mpn": mpn}, raw)
        return [parse(p) for p in ((raw or {}).get("SearchResults") or {}).get("Parts", [])]


def _price(s):
    m = re.search(r"[\d.,]+", s or "")
    return float(m.group(0).replace(",", "")) if m else None


def parse(p):
    breaks = [(int(b.get("Quantity", 1)), _price(b.get("Price"))) for b in p.get("PriceBreaks") or [] if _price(b.get("Price")) is not None]
    cur = ((p.get("PriceBreaks") or [{}])[0] or {}).get("Currency", "")
    stock = p.get("AvailabilityInStock") or (re.match(r"\d+", (p.get("Availability") or "").replace(",", "")) or [None])[0] or 0
    return Product(
        vendor="Mouser", mpn=p.get("ManufacturerPartNumber", ""), manufacturer=p.get("Manufacturer", ""), description=p.get("Description", ""),
        params={a.get("AttributeName"): a.get("AttributeValue") for a in p.get("ProductAttributes") or [] if a.get("AttributeName")},
        stock=int(stock), status=p.get("LifecycleStatus") or "", url=p.get("ProductDetailUrl", ""), datasheet=p.get("DataSheetUrl", ""),
        vendor_pn=p.get("MouserPartNumber", ""), currency=cur, price_breaks=breaks, category=p.get("Category", ""),
    )
