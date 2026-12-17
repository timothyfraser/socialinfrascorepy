import warnings

import pytest

import pandas as pd

import socialinfrascorepy as si

URL = "https://demo.supabase.co"


def test_sign_in_uses_expected_endpoint(http):
    http.reply(200, {
        "access_token": "access",
        "refresh_token": "refresh",
        "expires_in": 3600,
        "token_type": "bearer",
    })

    cli = si.client(URL, "anon")
    result = si.sign_in(cli, "user@example.com", "pw")

    assert http.last["url"] == f"{URL}/auth/v1/token"
    assert http.last["params"] == {"grant_type": "password"}
    assert http.last["json"]["email"] == "user@example.com"
    assert result["client"].access_token == "access"


def test_sign_in_bad_password_raises_server_message(http):
    http.reply(400, {"error_description": "Invalid login credentials"})
    with pytest.raises(si.SIScorecardError, match="Invalid login"):
        si.sign_in(si.client(URL, "anon"), "u@example.com", "bad")


def test_get_request_status_uses_expected_query(http):
    http.reply(200, [{"id": "req-1", "status": "success"}])

    authed = si.client(URL, "anon", access_token="token")
    df = si.get_request_status(authed, "req-1")

    assert http.last["method"] == "GET"
    assert http.last["url"].endswith("/rest/v1/requests")
    assert http.last["params"]["id"] == "eq.req-1"
    assert http.last["headers"]["Authorization"] == "Bearer token"
    assert df.iloc[0]["status"] == "success"


GEOM = {"type": "Polygon", "coordinates": [[[0, 0], [1, 0], [1, 1], [0, 0]]]}


def test_submit_request_serializes_theme_ids(http):
    http.reply(200, {"request": {"id": "req-2"}})

    authed = si.client(URL, "anon", access_token="token")
    result = si.submit_request(authed, geometry=GEOM, theme_ids=[1, 3, 4])

    assert http.last["url"].endswith("/rest/v1/rpc/fn_submit_request")
    assert http.last["json"]["p_theme_ids"] == "1,3,4"
    assert result["request"]["id"] == "req-2"


FAIR_USE_COLUMNS = [
    "tier",
    "display_name",
    "per_day",
    "day_requests",
    "remaining_today",
    "per_hour",
    "hour_requests",
    "remaining_this_hour",
    "km2_per_day",
    "day_km2",
    "km2_per_hour",
    "hour_km2",
    "concurrent",
    "running",
    "waiting_limit",
    "waiting",
    "hour_resets_at",
    "day_resets_at",
]


def _fair_use_payload(**limit_overrides):
    limits = {
        "concurrent": 3,
        "per_hour": 30,
        "per_day": 200,
        "km2_per_hour": 15000,
        "km2_per_day": 50000,
        "waiting": 20,
    }
    limits.update(limit_overrides)
    return {
        "tier": "free",
        "display_name": "Test User",
        "limits": limits,
        "usage": {
            "running": 1,
            "waiting": 0,
            "hour_requests": 4,
            "hour_km2": 12.5,
            "day_requests": 17,
            "day_km2": 140.25,
        },
        "resets": {
            "hour_at": "2026-10-11T15:00:00+00:00",
            "day_at": "2026-10-12T14:12:00+00:00",
        },
    }


def test_get_remaining_queries_calls_fair_use_status(http):
    http.reply(200, _fair_use_payload())

    authed = si.client(URL, "anon", access_token="token")
    df = si.get_remaining_queries(authed)

    assert http.last["method"] == "POST"
    assert http.last["url"].endswith("/rest/v1/rpc/fn_fair_use_status")
    assert http.last["json"] == {}
    assert http.last["headers"]["Authorization"] == "Bearer token"

    assert list(df.columns) == FAIR_USE_COLUMNS
    assert len(df) == 1
    row = df.iloc[0]
    assert row["tier"] == "free"
    assert row["display_name"] == "Test User"
    assert row["per_day"] == 200
    assert row["day_requests"] == 17
    assert row["remaining_today"] == 183
    assert row["per_hour"] == 30
    assert row["hour_requests"] == 4
    assert row["remaining_this_hour"] == 26
    assert row["km2_per_day"] == 50000
    assert row["day_km2"] == 140.25
    assert row["km2_per_hour"] == 15000
    assert row["hour_km2"] == 12.5
    assert row["concurrent"] == 3
    assert row["running"] == 1
    assert row["waiting_limit"] == 20
    assert row["waiting"] == 0
    assert row["hour_resets_at"] == pd.Timestamp("2026-10-11T15:00:00Z")
    assert row["day_resets_at"] == pd.Timestamp("2026-10-12T14:12:00Z")


def test_get_remaining_queries_unlimited_is_missing(http):
    payload = _fair_use_payload(
        per_day=-1,
        per_hour=-1,
        km2_per_day=-1,
        km2_per_hour=-1,
        concurrent=-1,
        waiting=-1,
    )
    payload["tier"] = "developer"
    payload["resets"] = {"hour_at": None, "day_at": None}
    http.reply(200, payload)

    authed = si.client(URL, "anon", access_token="token")
    df = si.get_remaining_queries(authed)

    row = df.iloc[0]
    assert row["tier"] == "developer"
    for col in (
        "per_day",
        "remaining_today",
        "per_hour",
        "remaining_this_hour",
        "km2_per_day",
        "km2_per_hour",
        "concurrent",
        "waiting_limit",
    ):
        assert pd.isna(row[col]), col
    # Usage is still reported when limits are unlimited.
    assert row["day_requests"] == 17
    assert row["hour_requests"] == 4
    assert pd.isna(row["hour_resets_at"])
    assert pd.isna(row["day_resets_at"])


def test_get_remaining_queries_never_negative(http):
    http.reply(200, _fair_use_payload(per_hour=3))

    authed = si.client(URL, "anon", access_token="token")
    df = si.get_remaining_queries(authed)

    assert df.iloc[0]["remaining_this_hour"] == 0


def test_get_remaining_queries_requires_sign_in(http):
    with pytest.raises(si.SIScorecardError, match="sign_in"):
        si.get_remaining_queries(si.client(URL, "anon"))
    assert http.calls == []


def test_submit_request_does_not_send_retired_params(http):
    http.reply(200, {"request": {"id": "req-3"}})
    authed = si.client(URL, "anon", access_token="token")

    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        si.submit_request(authed, geometry=GEOM, sites_grid_sqkm=2, n_keywords=9)

    payload = http.last["json"]
    assert "p_sites_grid_sqkm" not in payload
    assert "p_n_keywords" not in payload
    msgs = " ".join(str(w.message) for w in caught)
    assert "sites_grid_sqkm" in msgs and "n_keywords" in msgs and "ignored" in msgs


def test_submit_request_rejects_unknown_kwargs(http):
    authed = si.client(URL, "anon", access_token="token")
    with pytest.raises(TypeError, match="bogus"):
        si.submit_request(authed, geometry=GEOM, bogus=1)
    assert http.calls == []


def test_submit_request_requires_sign_in(http):
    with pytest.raises(si.SIScorecardError, match="sign_in"):
        si.submit_request(si.client(URL, "anon"), geometry=GEOM)
    assert http.calls == []


def test_deprecated_theme_aliases_warn_and_still_work(http):
    http.reply(200, [{"theme": 1, "type": "Park"}])
    cli = si.client(URL, "anon")
    with pytest.warns(DeprecationWarning, match="get_themes"):
        df = si.get_themes(cli)
    assert len(df) == 1

    http.reply(200, [{"theme": 1, "type": "Park", "term": "park"}])
    with pytest.warns(DeprecationWarning, match="get_theme_keywords"):
        si.get_theme_keywords(cli, theme_ids=[1])
    assert http.last["json"] == {"p_theme_ids": "1"}


def test_get_sites_posts_location_id(http):
    http.reply(200, [{"source": "overture"}])
    authed = si.client(URL, "anon", access_token="token")
    df = si.get_sites(authed, "42", limit=10)
    assert http.last["json"] == {"p_location_id": "42", "p_limit": 10}
    assert df.iloc[0]["source"] == "overture"
