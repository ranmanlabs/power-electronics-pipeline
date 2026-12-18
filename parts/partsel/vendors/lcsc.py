"""LCSC: first in the workbench's order of preference, but LCSC has no open search API. Access is by agreement
with LCSC; until then this client reports itself unconfigured and selection continues with Digi-Key and Mouser."""


class LCSC:
    name = "LCSC"
    configured = False

    def __init__(self, offline=False):
        pass

    def search(self, keywords, limit=50, offset=0, category=None):
        return []
