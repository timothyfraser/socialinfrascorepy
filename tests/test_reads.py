"""B2 to B5: reads need no sign-in, paged sites, GeoJSON, place aliases."""

import json

import pytest

import socialinfrascorepy as si
from socialinfrascorepy import _sites
from _fakes_reads import (
    FakeServer,
    MULTIPOLYGON,
    URL,
    boundary_collection,
    collection,
    header,
    install,
    site_feature,
)
from conftest import make_response

LA = "000000000000020"


@pytest.fixture
def server(monkeypatch):
    monkeypatch.setattr(_sites, "PAGE_PAUSE", 0)
    return install(monkeypatch)


def _sites_endpoint(server, total):
    def answer(call):
        p = call["params"]
        off, lim = int(p["offset"]), int(p["limit"])
        feats = [site_feature(i) for i in range(off, min(off + lim, total))]
        return make_response(200, collection(feats))

    server.route("/rest/v1/sites", answer)


# -- B3 ----------------------------------------------------------------------


def test_get_sites_pages_through_all_sites(server):
    _sites_endpoint(server, 2500)
    df = si.get_sites(si.client(URL, "anon"), "42")

    calls = server.calls_to("/rest/v1/sites")
    assert [c["params"]["offset"] for c in calls] == [0, 1000, 2000]
    assert all(c["params"]["limit"] == 1000 for c in calls)
    assert all(c["params"]["order"] == "id" for c in calls)
    assert all(c["params"]["location_id"] == "eq.42" for c in calls)
    assert len(df) == 2500
    assert df["id"].is_unique
    assert list(df["id"]) == list(range(2500))


def test_get_sites_limit_stops_early(server):
    _sites_endpoint(server, 2500)
    df = si.get_sites(si.client(URL, "anon"), "42", limit=1500)

    calls = server.calls_to("/rest/v1/sites")
    assert [(c["params"]["offset"], c["params"]["limit"]) for c in calls] == [
        (0, 1000),
        (1000, 500),
    ]
    assert len(df) == 1500


def test_get_sites_pauses_between_pages(server, monkeypatch):
    _sites_endpoint(server, 2500)
    slept = []
    monkeypatch.setattr(_sites.time, "sleep", slept.append)
    monkeypatch.setattr(_sites, "PAGE_PAUSE", 0.25)
    si.get_sites(si.client(URL, "anon"), "42")
    assert slept == [0.25, 0.25]


def test_get_sites_does_not_use_old_rpc(server):
    _sites_endpoint(server, 3)
    si.get_sites(si.client(URL, "anon"), "42")
    assert not any("fn_get_sites_by_location_id" in c["url"] for c in server.calls)


# -- B4 ----------------------------------------------------------------------


def test_get_sites_has_lon_lat_and_no_geometry(server):
    _sites_endpoint(server, 3)
    df = si.get_sites(si.client(URL, "anon"), "42")
    assert header(server.calls[0], "Accept") == "application/geo+json"
    assert "longitude" in df.columns and "latitude" in df.columns
    assert "geometry" not in df.columns
    assert df.iloc[0]["latitude"] == 34.0


def test_get_sites_empty_has_columns(server):
    server.route("/rest/v1/sites", lambda c: make_response(200, collection([])))
    df = si.get_sites(si.client(URL, "anon"), "42")
    assert df.empty
    assert {"id", "longitude", "latitude"} <= set(df.columns)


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
    server.route("/rest/v1/sites", lambda c: make_response(200, collection([])))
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
