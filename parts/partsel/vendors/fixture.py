"""Offline vendor for tests and dry runs: serves Digi-Key-shaped records from tests/fixtures/digikey/<category>.json.
The fixture parts are fictional (manufacturer 'Fixture Semi'); they exercise the selection logic only."""
import json
from pathlib import Path

from .digikey import parse

DIR = Path(__file__).resolve().parents[2] / "tests" / "fixtures" / "digikey"


class Fixture:
    name = "Fixture"
    configured = True

    def __init__(self, directory=None):
        self.dir = Path(directory) if directory else DIR
        self.calls = []

    def search(self, keywords, limit=50, offset=0, category=None):
        self.calls.append(keywords)
        if offset:
            return []
        out = []
        for f in sorted(self.dir.glob("*.json")):
            if category and f.stem != category:
                continue
            out += [parse(p, "USD") for p in json.loads(f.read_text()).get("Products", [])]
        return out
