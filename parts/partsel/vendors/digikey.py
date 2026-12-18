"""Digi-Key Product Information API v4 (keyword search, client-credentials OAuth).

Field names follow Digi-Key's v4 documentation; the parser reads them defensively, so a renamed field shows up as a
missing value (and an 'unverified' part) rather than a crash. Confirm on the first live run.
"""
import os
import time

from . import Cache, Product, VendorError
from .http import request

PROD = "https://api.digikey.com"
SANDBOX = "https://sandbox-api.digikey.com"


class DigiKey:
    name = "Digi-Key"

    def __init__(self, offline=False):
        self.id = os.environ.get("DIGIKEY_CLIENT_ID", "")
        self.secret = os.environ.get("DIGIKEY_CLIENT_SECRET", "")
        self.base = SANDBOX if os.environ.get("DIGIKEY_SANDBOX", "0") == "1" else PROD
        self.site = os.environ.get("DIGIKEY_SITE", "US")
        self.currency = os.environ.get("DIGIKEY_CURRENCY", "USD")
        self.cache = Cache("digikey", offline=offline)
        self.offline = offline
        self._token = None
        self._expires = 0.0

    @property
    def configured(self):
        return bool(self.id and self.secret)

    def _auth(self):
        if self._token and time.time() < self._expires - 60:
            return self._token
        if not self.configured:
            raise VendorError("Digi-Key keys not set: copy parts/.env.example to parts/.env and fill in DIGIKEY_CLIENT_ID and DIGIKEY_CLIENT_SECRET.")
        r = request("POST", self.base + "/v1/oauth2/token", form={"client_id": self.id, "client_secret": self.secret, "grant_type": "client_credentials"})
        self._token = r["access_token"]
        self._expires = time.time() + float(r.get("expires_in", 600))
        return self._token

    def search(self, keywords, limit=50, offset=0, category=None):
        key = {"kw": keywords, "limit": limit, "offset": offset, "site": self.site, "cur": self.currency, "base": self.base}
        raw = self.cache.get(key)
        if raw is None:
            if self.offline:
                return []
            raw = request("POST", self.base + "/products/v4/search/keyword", headers={
                "Authorization": "Bearer " + self._auth(), "X-DIGIKEY-Client-Id": self.id,
                "X-DIGIKEY-Locale-Site": self.site, "X-DIGIKEY-Locale-Language": "en", "X-DIGIKEY-Locale-Currency": self.currency,
            }, body={"Keywords": keywords, "Limit": limit, "Offset": offset})
            self.cache.put(key, raw)
        return [parse(p, self.currency) for p in (raw or {}).get("Products", [])]


def parse(p, currency=""):
    """One v4 product record to a Product. Picks the cut-tape or tube variation with the lowest first price break."""
    params = {}
    for x in p.get("Parameters", []) or []:
        name, val = x.get("ParameterText"), x.get("ValueText")
        if name and val is not None:
            params[name] = str(val)
    desc = p.get("Description") or {}
    variations = p.get("ProductVariations") or []
    best = None
    for v in variations:
        sp = v.get("StandardPricing") or []
        if not sp:
            continue
        pkg = ((v.get("PackageType") or {}).get("Name") or "")
        first_q = min(b.get("BreakQuantity", 1) for b in sp)
        score = (first_q, "Reel" in pkg and "Digi-Reel" not in pkg)
        if best is None or score < best[0]:
            best = (score, v, pkg, sp)
    breaks, vpn, pkg = [], "", ""
    if best:
        _, v, pkg, sp = best
        breaks = [(int(b.get("BreakQuantity", 1)), float(b.get("UnitPrice", 0))) for b in sp]
        vpn = v.get("DigiKeyProductNumber", "")
    elif p.get("UnitPrice") is not None:
        breaks = [(1, float(p["UnitPrice"]))]
    cat = p.get("Category") or {}
    return Product(
        vendor="Digi-Key", mpn=p.get("ManufacturerProductNumber", ""), manufacturer=(p.get("Manufacturer") or {}).get("Name", ""),
        description=desc.get("DetailedDescription") or desc.get("ProductDescription", ""), params=params,
        stock=int(p.get("QuantityAvailable") or 0), status=(p.get("ProductStatus") or {}).get("Status", ""),
        url=p.get("ProductUrl", ""), datasheet=p.get("DatasheetUrl", ""), vendor_pn=vpn, package=pkg,
        currency=currency, price_breaks=breaks, category=cat.get("Name", ""),
    )
