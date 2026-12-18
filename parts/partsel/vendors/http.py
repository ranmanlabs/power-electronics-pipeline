"""Small JSON-over-HTTPS helper on the standard library. Never logs URLs or headers: they can carry keys."""
import json
import urllib.error
import urllib.parse
import urllib.request

from . import VendorError


def request(method, url, *, headers=None, body=None, form=None, timeout=30):
    data = None
    h = dict(headers or {})
    if form is not None:
        data = urllib.parse.urlencode(form).encode()
        h["Content-Type"] = "application/x-www-form-urlencoded"
    elif body is not None:
        data = json.dumps(body).encode()
        h["Content-Type"] = "application/json"
    h.setdefault("Accept", "application/json")
    req = urllib.request.Request(url, data=data, headers=h, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read().decode() or "null")
    except urllib.error.HTTPError as e:
        detail = e.read().decode(errors="replace")[:500]
        raise VendorError(f"HTTP {e.code} from {urllib.parse.urlsplit(url).netloc}: {detail}") from None
    except urllib.error.URLError as e:
        raise VendorError(f"Could not reach {urllib.parse.urlsplit(url).netloc}: {e.reason}") from None
