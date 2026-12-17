"""B2 to B5, B11: reads need no sign-in, one-request sites, GeoJSON, place aliases."""

import json
import math

import pytest

import socialinfrascorepy as si
from _fakes_reads import (
    API_URL,
    MULTIPOLYGON,
    URL,
    boundary_collection,
    collection,
    header,
    install,
    site_feature,
    sites_response,
)
from conftest import make_response
from socialinfrascorepy import _http

LA = "000000000000020"

SITE_COLUMNS = ["place_id", "name", "type", "sources", "longitude", "latitude"]


@pytest.fixture
def server(monkeypatch):
    monkeypatch.delenv("SI_API_URL", raising=False)
    monkeypatch.setattr(_http, "RETRY_PAUSE", 0)
    return install(monkeypatch)


def _sites_endpoint(server, total):
    server.route(
        "/sites/geojson", lambda call: make_response(200, sites_response(total))
    )


# -- B11: sites from the open REST API -----------------------------------------


def test_get_sites_sends_one_get_to_the_default_api_url(server):
    _sites_endpoint(server, 3)
    si.get_sites(si.client(URL, "anon"), "42")

    assert len(server.calls) == 1
    call = server.calls[0]
    assert call["method"] == "GET"
    assert call["url"] == f"{API_URL}/locations/42/sites/geojson"


def test_get_sites_url_encodes_the_location_id(server):
    _sites_endpoint(server, 1)
    si.get_sites(si.client(URL, "anon"), " a/b c ")
    assert server.calls[0]["url"] == f"{API_URL}/locations/a%2Fb%20c/sites/geojson"


def test_get_sites_uses_si_api_url_from_the_environment(server, monkeypatch):
    monkeypatch.setenv("SI_API_URL", "https://api.example.org/base//")
    _sites_endpoint(server, 1)
    si.get_sites(si.client(URL, "anon"), "42")
    assert (
        server.calls[0]["url"] == "https://api.example.org/base/locations/42/sites/geojson"
    )


def test_get_sites_empty_si_api_url_falls_back_to_default(server, monkeypatch):
    monkeypatch.setenv("SI_API_URL", "  ")
    _sites_endpoint(server, 1)
    si.get_sites(si.client(URL, "anon"), "42")
    assert server.calls[0]["url"].startswith(API_URL + "/")


def test_get_sites_uses_the_api_url_argument(server, monkeypatch):
    monkeypatch.setenv("SI_API_URL", "https://env.example.org")
    _sites_endpoint(server, 1)
    cli = si.client(URL, "anon", api_url="https://arg.example.org/")
    assert cli.api_url == "https://arg.example.org"
    si.get_sites(cli, "42")
    assert server.calls[0]["url"] == "https://arg.example.org/locations/42/sites/geojson"


def test_get_sites_sends_no_credentials_even_when_signed_in(server):
    _sites_endpoint(server, 2)
    authed = si.client(URL, "anon", access_token="tok", refresh_token="ref")
    si.get_sites(authed, "42")
    call = server.calls[0]
    assert header(call, "Authorization") is None
    assert header(call, "apikey") is None
    assert not any(v in ("tok", "anon", "Bearer tok", "Bearer anon") for v in call["headers"].values())


def test_get_sites_has_the_six_columns_in_order(server):
    _sites_endpoint(server, 3)
    df = si.get_sites(si.client(URL, "anon"), "42")
    assert list(df.columns) == SITE_COLUMNS
    assert len(df) == 3
    assert list(df["place_id"]) == ["p0", "p1", "p2"]
    assert df.iloc[0]["name"] == "s0"
    assert df.iloc[0]["type"] == "Park"
    assert df.iloc[0]["sources"] == "overture"
    assert df.iloc[0]["latitude"] == 34.0
    assert df.iloc[0]["longitude"] == -118.0
    assert "geometry" not in df.columns


def test_get_sites_keeps_the_served_order_and_both_sources(server):
    feats = [site_feature(2, "google_places+overture"), site_feature(1, "google_places")]
    server.route(
        "/sites/geojson", lambda c: make_response(200, collection(feats))
    )
    df = si.get_sites(si.client(URL, "anon"), "42")
    assert list(df["place_id"]) == ["p2", "p1"]
    assert list(df["sources"]) == ["google_places+overture", "google_places"]


def test_get_sites_limit_keeps_the_first_rows(server):
    _sites_endpoint(server, 10)
    df = si.get_sites(si.client(URL, "anon"), "42", limit=4)
    assert list(df["place_id"]) == ["p0", "p1", "p2", "p3"]
    assert len(server.calls) == 1


def test_get_sites_limit_above_the_count_returns_all(server):
    _sites_endpoint(server, 3)
    assert len(si.get_sites(si.client(URL, "anon"), "42", limit=100)) == 3


@pytest.mark.parametrize("bad", [0, -1, "x"])
def test_get_sites_rejects_a_bad_limit_before_any_call(server, bad):
    with pytest.raises(si.SIScorecardError):
        si.get_sites(si.client(URL, "anon"), "42", limit=bad)
    assert server.calls == []


def test_get_sites_missing_or_non_point_geometry_is_nan(server):
    no_geom = site_feature(0)
    no_geom["geometry"] = None
    line = site_feature(1)
    line["geometry"] = {"type": "LineString", "coordinates": [[0, 0], [1, 1]]}
    server.route(
        "/sites/geojson",
        lambda c: make_response(200, collection([no_geom, line, site_feature(2)])),
    )
    df = si.get_sites(si.client(URL, "anon"), "42")
    assert len(df) == 3
    assert math.isnan(df.iloc[0]["longitude"]) and math.isnan(df.iloc[0]["latitude"])
    assert math.isnan(df.iloc[1]["longitude"]) and math.isnan(df.iloc[1]["latitude"])
    assert df.iloc[2]["latitude"] == 34.0


def test_get_sites_zero_features_gives_an_empty_frame_with_columns(server):
    server.route(
        "/sites/geojson", lambda c: make_response(200, sites_response(0))
    )
    df = si.get_sites(si.client(URL, "anon"), "42")
    assert df.empty
    assert list(df.columns) == SITE_COLUMNS


def test_get_sites_404_raises_with_the_servers_message(server):
    server.route(
        "/sites/geojson",
        lambda c: make_response(404, {"error": "Location not found"}),
    )
    with pytest.raises(si.SIScorecardError, match="Location not found") as err:
        si.get_sites(si.client(URL, "anon"), "nope")
    assert err.value.status == 404
    assert len(server.calls) == 1


def test_get_sites_400_raises_with_status(server):
    server.route(
        "/sites/geojson", lambda c: make_response(400, {"error": "Bad location id"})
    )
    with pytest.raises(si.SIScorecardError, match="Bad location id") as err:
        si.get_sites(si.client(URL, "anon"), "!")
    assert err.value.status == 400


def test_get_sites_retries_a_503_twice_then_stops(server):
    server.route(
        "/sites/geojson", lambda c: make_response(503, {"message": "unavailable"})
    )
    with pytest.raises(si.SIScorecardError, match="unavailable") as err:
        si.get_sites(si.client(URL, "anon"), "42")
    assert err.value.status == 503
    assert len(server.calls) == 3


def test_get_sites_never_retries_a_429(server):
    server.route(
        "/sites/geojson", lambda c: make_response(429, {"error": "slow down"})
    )
    with pytest.raises(si.SIScorecardError) as err:
        si.get_sites(si.client(URL, "anon"), "42")
    assert err.value.status == 429
    assert len(server.calls) == 1


def test_get_sites_uses_the_60_second_timeout(server):
    _sites_endpoint(server, 1)
    si.get_sites(si.client(URL, "anon"), "42")
    assert server.calls[0]["timeout"] == 60


def test_get_sites_does_not_touch_postgrest(server):
    _sites_endpoint(server, 3)
    si.get_sites(si.client(URL, "anon"), "42")
    assert not any(URL in c["url"] for c in server.calls)
    assert not any("/rest/v1/" in c["url"] for c in server.calls)


def test_sign_in_keeps_the_api_url(server):
    server.route(
        "/auth/v1/token",
        lambda c: make_response(
            200, {"access_token": "a", "refresh_token": "r", "expires_in": 3600}
        ),
    )
    cli = si.client(URL, "anon", api_url="https://arg.example.org")
    out = si.sign_in(cli, "me@example.com", "pw")
    assert out["client"].api_url == "https://arg.example.org"
    assert cli.api_url == "https://arg.example.org"
    assert cli.access_token == "a"


def test_client_api_url_default_equality_and_repr(server, monkeypatch):
    cli = si.client(URL, "anon")
    assert cli.api_url == API_URL
    assert cli == si.client(URL, "anon")
    assert cli != si.client(URL, "anon", api_url="https://other.example.org")
    assert "api_url='https://other.example.org'" in repr(
        si.client(URL, "anon", api_url="https://other.example.org")
    )
    with pytest.raises(si.SIScorecardError):
        si.client(URL, "anon", api_url="")
    monkeypatch.setenv("SI_API_URL", "https://env.example.org/")
    assert si.client(URL, "anon").api_url == "https://env.example.org"


def test_boundary_geometry_is_geojson_string(server):
    server.route(
        "/rpc/fn_bounds_by_location_id",
        lambda c: make_response(200, boundary_collection()),
    )
    df = si.get_boundary_by_location_id(si.client(URL, "anon"), LA)
    assert header(server.calls[0], "Accept") == "application/geo+json"
    assert isinstance(df.iloc[0]["geometry"], str)
    assert json.loads(df.iloc[0]["geometry"]) == MULTIPOLYGON
    assert df.iloc[0]["osm_id"] == 1


def test_boundary_empty_has_columns(server):
    server.route(
        "/rpc/fn_bounds_by_location_id",
        lambda c: make_response(200, collection([])),
    )
    df = si.get_boundary_by_location_id(si.client(URL, "anon"), LA)
    assert df.empty and "geometry" in df.columns


def test_boundary_geometry_round_trips_into_submit_request(server):
    server.route(
        "/rpc/fn_bounds_by_location_id",
        lambda c: make_response(200, boundary_collection()),
    )
    server.route(
        "/rpc/fn_submit_request",
        lambda c: make_response(200, {"request": {"id": "r1"}}),
    )
    anon = si.client(URL, "anon")
    geom = si.get_boundary_by_location_id(anon, LA).iloc[0]["geometry"]
    authed = si.client(URL, "anon", access_token="tok")
    si.submit_request(authed, geometry=geom)
    sent = server.calls_to("/rpc/fn_submit_request")[0]["json"]
    assert sent["p_geometry_geojson"] == MULTIPOLYGON
    assert set(sent) == {
        "p_geometry_geojson",
        "p_name",
        "p_display_name",
        "p_country",
        "p_state",
        "p_place_name",
    }


def test_get_scorecard_has_no_geojson_header(server):
    server.route(
        "/rpc/fn_scorecard_result_by_location_id",
        lambda c: make_response(200, [{"density": 1}]),
    )
    df = si.get_scorecard(si.client(URL, "anon"), LA)
    call = server.calls[0]
    assert header(call, "Accept") != "application/geo+json"
    assert call["json"]["p_location_id"] == LA
    assert df.iloc[0]["density"] == 1


# -- B5 ----------------------------------------------------------------------


def _alias_server(server, normal_rows):
    server.route(
        "/rpc/fn_bounds_by_location_id",
        lambda c: make_response(200, boundary_collection(LA)),
    )
    server.route(
        "/rpc/fn_location_lookup_by_place_name",
        lambda c: make_response(200, normal_rows),
    )


@pytest.mark.parametrize("text", ["Los Angeles", "los angeles", "  LOS ANGELES "])
def test_alias_found_when_normal_search_is_empty(server, text):
    _alias_server(server, [])
    df = si.search_locations(si.client(URL, "anon"), text)
    assert list(df["location_id"]) == [LA]
    row = df.iloc[0]
    assert row["place_name"] == "Los Angeles"
    assert row["state"] == "CA" and row["country"] == "US"
    assert row["area_id"] == "a1"


def test_alias_not_duplicated_when_normal_search_returns_it(server):
    _alias_server(
        server,
        [
            {
                "location_id": LA,
                "area_type": "bounds",
                "area_id": "a1",
                "place_name": "La",
                "country": "US",
                "state": "CA",
            }
        ],
    )
    df = si.search_locations(si.client(URL, "anon"), "Los Angeles")
    assert list(df["location_id"]) == [LA]
    assert df.iloc[0]["place_name"] == "Los Angeles"


def test_official_places_come_before_user_places_and_limit_holds(server):
    rows = [
        {"location_id": f"USR{i}", "area_type": "bounds", "area_id": f"u{i}",
         "place_name": "Los Angeles x", "country": "US", "state": "CA"}
        for i in range(5)
    ]
    _alias_server(server, rows)
    df = si.search_locations(si.client(URL, "anon"), "Los Angeles", limit=3)
    assert len(df) == 3
    assert df.iloc[0]["location_id"] == LA
    assert df.iloc[1]["location_id"].startswith("USR")


def test_official_before_usr_without_alias(server):
    server.route(
        "/rpc/fn_location_lookup_by_place_name",
        lambda c: make_response(
            200,
            [
                {"location_id": "USR9", "place_name": "Ithaca"},
                {"location_id": "000000000000007", "place_name": "Ithaca"},
            ],
        ),
    )
    df = si.search_locations(si.client(URL, "anon"), "Ithaca")
    assert list(df["location_id"]) == ["000000000000007", "USR9"]


def test_no_alias_means_no_id_fetch(server):
    server.route(
        "/rpc/fn_location_lookup_by_place_name", lambda c: make_response(200, [])
    )
    df = si.search_locations(si.client(URL, "anon"), "Atlantis")
    assert df.empty
    assert server.calls_to("/rpc/fn_bounds_by_location_id") == []


def test_boundary_by_place_name_uses_alias_by_id(server):
    server.route(
        "/rpc/fn_bounds_by_location_id",
        lambda c: make_response(200, boundary_collection(LA)),
    )
    df = si.get_boundary_by_place_name(si.client(URL, "anon"), "los angeles")
    assert server.calls[0]["json"] == {"p_location_id": LA}
    assert df.iloc[0]["location_id"] == LA


def test_boundary_by_place_name_without_alias_uses_name_rpc(server):
    server.route(
        "/rpc/fn_bounds_by_place_name",
        lambda c: make_response(200, boundary_collection("7")),
    )
    df = si.get_boundary_by_place_name(si.client(URL, "anon"), "Ithaca", state="NY")
    assert server.calls[0]["json"]["p_place_name"] == "Ithaca"
    assert header(server.calls[0], "Accept") == "application/geo+json"
    assert df.iloc[0]["location_id"] == "7"


# -- B2 ----------------------------------------------------------------------


def test_reads_work_with_no_sign_in(server):
    anon = si.client(URL, "anon")
    server.route("/sites/geojson", lambda c: make_response(200, collection([])))
    si.search_locations(anon, "Ithaca")
    si.get_boundary_by_location_id(anon, "7")
    si.get_boundary_by_area_id(anon, "123e4567-e89b-42d3-a456-426614174000")
    si.get_boundary_by_place_name(anon, "Ithaca")
    si.get_scorecard(anon, "7")
    si.get_sites(anon, "7")
    assert len(server.calls) == 6


@pytest.mark.parametrize(
    "call",
    [
        lambda c: si.submit_request(
            c, geometry={"type": "Polygon", "coordinates": []}
        ),
        lambda c: si.get_request_status(c, "r1"),
        lambda c: si.get_requests(c),
        lambda c: si.get_usage(c),
        lambda c: si.get_remaining_queries(c),
    ],
)
def test_signed_in_only_functions_refuse_with_zero_calls(server, call):
    with pytest.raises(si.SIScorecardError, match="sign_in"):
        call(si.client(URL, "anon"))
    assert server.calls == []


def test_submit_request_is_sent_once_on_503(server):
    server.route(
        "/rpc/fn_submit_request",
        lambda c: make_response(503, {"message": "unavailable"}),
    )
    authed = si.client(URL, "anon", access_token="tok")
    with pytest.raises(si.SIScorecardError, match="unavailable"):
        si.submit_request(authed, geometry={"type": "Polygon", "coordinates": []})
    assert len(server.calls) == 1
