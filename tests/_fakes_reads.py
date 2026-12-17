"""A fake server that answers by URL, for the read-function tests."""

import json as _json

import requests

from conftest import make_response

URL = "https://demo.supabase.co"


class FakeServer:
    """Records calls; ``routes`` maps a URL suffix to a function(call)->response."""

    def __init__(self):
        self.calls = []
        self.routes = {}

    def route(self, suffix, fn):
        self.routes[suffix] = fn

    def request(self, method, url, **kwargs):
        call = {"method": method, "url": url, **kwargs}
        self.calls.append(call)
        for suffix, fn in self.routes.items():
            if url.endswith(suffix):
                return fn(call)
        return make_response(200, [])

    def calls_to(self, suffix):
        return [c for c in self.calls if c["url"].endswith(suffix)]


def install(monkeypatch):
    server = FakeServer()

    def request(session, method, url, **kwargs):
        return server.request(method, url, **kwargs)

    monkeypatch.setattr(requests.Session, "request", request)
    return server


def header(call, name):
    """Case-insensitive request-header lookup (None when absent)."""
    for key, value in (call.get("headers") or {}).items():
        if key.lower() == name.lower():
            return value
    return None


def site_feature(i, location_id="42"):
    return {
        "type": "Feature",
        "geometry": {"type": "Point", "coordinates": [-118.0 + i / 1e5, 34.0]},
        "properties": {"id": i, "location_id": location_id, "name": f"s{i}"},
    }


def collection(features):
    return {"type": "FeatureCollection", "features": features}


MULTIPOLYGON = {
    "type": "MultiPolygon",
    "coordinates": [[[[0, 0], [1, 0], [1, 1], [0, 0]]]],
}


def boundary_collection(location_id="000000000000020"):
    return collection(
        [
            {
                "type": "Feature",
                "geometry": MULTIPOLYGON,
                "properties": {
                    "location_id": location_id,
                    "area_type": "bounds",
                    "area_id": "a1",
                    "bounds_id": "b1",
                    "name": "la",
                    "display_name": None,
                    "osm_id": 1,
                },
            }
        ]
    )


def dumps(obj):
    return _json.dumps(obj)
