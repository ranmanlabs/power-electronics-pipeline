"""Vendor clients. Each returns Product records in one shape, whatever the vendor's own format."""
import hashlib
import json
import os
import time
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CACHE = ROOT / "cache"


@dataclass
class Product:
    vendor: str
    mpn: str
    manufacturer: str
    description: str = ""
    params: dict = field(default_factory=dict)  # parameter name -> value text, as the vendor gives it
    stock: int = 0
    status: str = ""  # lifecycle as the vendor states it, e.g. 'Active', 'Not For New Designs', 'Obsolete'
    url: str = ""
    datasheet: str = ""
    vendor_pn: str = ""
    package: str = ""
    currency: str = ""
    price_breaks: list = field(default_factory=list)  # [(quantity, unit price)]
    category: str = ""

    def unit_price(self, qty):
        """Unit price at a quantity, from the price breaks; None if the vendor gave none."""
        best = None
        for q, p in sorted(self.price_breaks):
            if q <= max(qty, 1):
                best = p
        if best is None and self.price_breaks:
            best = sorted(self.price_breaks)[0][1]  # below the minimum order: quote the first break
        return best


def load_env(path=None):
    """Reads parts/.env into os.environ (values already set in the environment win)."""
    p = Path(path) if path else ROOT / ".env"
    if not p.exists():
        return
    for line in p.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


class Cache:
    """Raw vendor responses on disk, keyed by request, so re-runs do not spend the daily API quota."""

    def __init__(self, name, max_age_h=24.0, offline=False):
        self.dir = CACHE / name
        self.max_age = max_age_h * 3600
        self.offline = offline

    def _path(self, key):
        return self.dir / (hashlib.sha256(json.dumps(key, sort_keys=True).encode()).hexdigest()[:24] + ".json")

    def get(self, key):
        p = self._path(key)
        if p.exists() and (self.offline or time.time() - p.stat().st_mtime < self.max_age):
            return json.loads(p.read_text())
        return None

    def put(self, key, value):
        self.dir.mkdir(parents=True, exist_ok=True)
        self._path(key).write_text(json.dumps(value))


class VendorError(RuntimeError):
    pass
