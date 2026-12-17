import pytest
import requests

import socialinfrascorepy as si
from socialinfrascorepy import _http
from socialinfrascorepy._themes import _get_themes

URL = "https://demo.supabase.co"


def anon():
    return si.client(URL, "anon-key")


def authed():
    return si.client(URL, "anon-key", access_token="user-token")


def test_anonymous_call_sends_apikey_and_anon_bearer(http):
    http.reply(200, [{"theme": 1, "type": "Park"}])
    out = _http.perform(anon(), "/rest/v1/rpc/fn_get_themes", json={})

    assert out == [{"theme": 1, "type": "Park"}]
    call = http.last
    assert call["method"] == "POST"
    assert call["url"] == f"{URL}/rest/v1/rpc/fn_get_themes"
    assert call["headers"]["apikey"] == "anon-key"
    assert call["headers"]["Authorization"] == "Bearer anon-key"
    assert call["json"] == {}


def test_authenticated_call_sends_user_bearer(http):
    http.reply(200, [])
    _http.perform(authed(), "/rest/v1/requests", method="get", params={"limit": 1}, auth=True)

    call = http.last
    assert call["method"] == "GET"
    assert call["headers"]["apikey"] == "anon-key"
    assert call["headers"]["Authorization"] == "Bearer user-token"
    assert call["params"] == {"limit": 1}


def test_auth_required_raises_before_any_network(http):
    with pytest.raises(si.SIScorecardError, match="sign_in"):
        _http.perform(anon(), "/rest/v1/requests", method="GET", auth=True)
    assert http.calls == []


def test_non_auth_call_ignores_token_and_uses_anon_bearer(http):
    http.reply(200, {})
    _http.perform(authed(), "/auth/v1/signup", json={"email": "a"})
    assert http.last["headers"]["Authorization"] == "Bearer anon-key"


def test_path_joining_tolerates_missing_leading_slash(http):
    http.reply(200, [])
    _http.perform(anon(), "rest/v1/x")
    assert http.last["url"] == f"{URL}/rest/v1/x"


def test_postgrest_error_message_is_surfaced(http):
    http.reply(401, {"message": "JWT expired", "code": "PGRST301"})
    with pytest.raises(si.SIScorecardError, match="JWT expired") as exc:
        _http.perform(authed(), "/rest/v1/requests", method="GET", auth=True)
    assert exc.value.status_code == 401


def test_gotrue_error_messages_are_surfaced(http):
    http.reply(400, {"error": "invalid_grant", "error_description": "Invalid login credentials"})
    with pytest.raises(si.SIScorecardError, match="Invalid login credentials"):
        _http.perform(anon(), "/auth/v1/token", params={"grant_type": "password"})

    http.reply(422, {"msg": "Password should be at least 6 characters"})
    with pytest.raises(si.SIScorecardError, match="at least 6"):
        _http.perform(anon(), "/auth/v1/signup")


def test_non_json_error_falls_back_to_body_text(http):
    http.reply(502, text="Bad gateway")
    with pytest.raises(si.SIScorecardError, match="Bad gateway"):
        _http.perform(anon(), "/rest/v1/x")


def test_empty_body_returns_empty_list(http):
    http.reply(200, text="")
    assert _http.perform(anon(), "/rest/v1/x") == []


def test_transport_failure_becomes_si_error(http):
    http.error = requests.ConnectionError("no route")
    with pytest.raises(si.SIScorecardError, match="no route"):
        _http.perform(anon(), "/rest/v1/x")


def test_every_module_routes_through_perform(http):
    """No module other than _http may import requests."""
    import pathlib

    src = pathlib.Path(_http.__file__).parent
    offenders = [
        p.name
        for p in src.glob("*.py")
        if p.name != "_http.py" and "import requests" in p.read_text()
    ]
    assert offenders == []


def test_pyodide_patch_is_noop_outside_browser():
    assert _http._patch_for_pyodide() is False


def test_pyodide_patch_calls_pyodide_http_when_available(monkeypatch):
    import sys
    import types

    calls = []
    fake = types.SimpleNamespace(patch_all=lambda: calls.append("patched"))
    monkeypatch.setattr(sys, "platform", "emscripten")
    monkeypatch.setitem(sys.modules, "pyodide_http", fake)
    monkeypatch.setattr(_http, "_PYODIDE_PATCHED", False)

    assert _http._patch_for_pyodide() is True
    assert calls == ["patched"]


def test_pyodide_patch_survives_missing_pyodide_http(monkeypatch):
    import sys

    monkeypatch.setattr(sys, "platform", "emscripten")
    monkeypatch.setitem(sys.modules, "pyodide_http", None)  # forces ImportError
    monkeypatch.setattr(_http, "_PYODIDE_PATCHED", False)
    assert _http._patch_for_pyodide() is False


# --- B1: error messages -----------------------------------------------------


def test_b1_message_order_message_msg_description_error(http):
    body = {
        "message": "m", "msg": "g", "error_description": "d", "error": "e",
    }
    for drop, expected in [(None, "m"), ("message", "g"), ("msg", "d"), ("error_description", "e")]:
        if drop:
            body.pop(drop)
        http.reply(400, dict(body))
        with pytest.raises(si.SIScorecardError) as exc:
            _http.perform(anon(), "/rest/v1/x")
        assert str(exc.value) == expected
        assert "{" not in str(exc.value)


def test_b1_retry_at_sentence_and_attributes(http):
    http.reply(429, {
        "code": "PT429",
        "message": "Fair-use limit reached.",
        "hint": "Slow down. retry_at=2026-12-17T19:05:00Z",
    })
    with pytest.raises(si.SIScorecardError) as exc:
        _http.perform(anon(), "/rest/v1/x")
    err = exc.value
    assert err.status == 429 and err.status_code == 429
    assert err.retry_at is not None and err.retry_at.tzinfo is not None
    assert (err.retry_at.year, err.retry_at.month, err.retry_at.day) == (2026, 12, 17)
    assert err.retry_at.utcoffset().total_seconds() == 0
    import re

    assert str(err).startswith("Fair-use limit reached. Try again after ")
    assert re.search(r"Try again after \d{4}-\d\d-\d\d \d\d:\d\d", str(err))
    assert str(err).endswith(".")


def test_b1_no_hint_means_no_retry_at(http):
    http.reply(500, {"message": "boom"})
    with pytest.raises(si.SIScorecardError) as exc:
        _http.perform(anon(), "/rest/v1/x")
    assert exc.value.retry_at is None
    assert "Try again" not in str(exc.value)


# --- B2: bearer and auth=True -----------------------------------------------


def test_b2_auth_true_refused_with_zero_calls_and_account_message(http):
    with pytest.raises(si.SIScorecardError, match="signed-in account") as exc:
        _http.perform(anon(), "/rest/v1/requests", method="GET", auth=True)
    assert "sign_up()" in str(exc.value) and "sign_in(client(), email, password)" in str(exc.value)
    assert http.calls == []


def test_b2_signed_out_read_sends_publishable_key_signed_in_sends_token(http):
    http.reply(200, [])
    _http.perform(anon(), "/rest/v1/sites", method="GET")
    assert http.last["headers"]["Authorization"] == "Bearer anon-key"

    http.reply(200, [])
    _http.perform(authed(), "/rest/v1/sites", method="GET")  # auth=False
    assert http.last["headers"]["Authorization"] == "Bearer user-token"
    assert http.last["headers"]["apikey"] == "anon-key"


def test_headers_merge_over_defaults(http):
    http.reply(200, [])
    _http.perform(anon(), "/rest/v1/sites", method="GET", headers={"Accept": "application/geo+json", "Prefer": "count=exact"})
    sent = http.last["headers"]
    assert sent["Accept"] == "application/geo+json"
    assert sent["Prefer"] == "count=exact"
    assert sent["apikey"] == "anon-key"


# --- B6: renewal ------------------------------------------------------------


def test_b6_token_with_30s_left_is_renewed_once_and_caller_sees_it(http):
    import time

    cli = si.client(URL, "anon-key", access_token="old-token", refresh_token="old-refresh")
    cli._session.expires_at = time.time() + 30
    http.reply(200, {"access_token": "new-token", "refresh_token": "new-refresh", "expires_in": 3600})
    http.reply(200, [{"ok": 1}])

    out = _http.perform(cli, "/rest/v1/requests", method="GET", auth=True)

    assert out == [{"ok": 1}]
    assert len(http.calls) == 2
    renew, real = http.calls
    assert renew["url"] == f"{URL}/auth/v1/token"
    assert renew["params"] == {"grant_type": "refresh_token"}
    assert renew["json"] == {"refresh_token": "old-refresh"}
    assert real["headers"]["Authorization"] == "Bearer new-token"
    assert cli.access_token == "new-token"
    assert cli.refresh_token == "new-refresh"

    # a second call does not renew again
    http.reply(200, [])
    _http.perform(cli, "/rest/v1/requests", method="GET", auth=True)
    assert len(http.calls) == 3


def test_b6_failed_renewal_says_sign_in_again(http):
    import time

    cli = si.client(URL, "anon-key", access_token="old", refresh_token="r")
    cli._session.expires_at = time.time() + 5
    http.reply(400, {"error_description": "Invalid Refresh Token"})
    with pytest.raises(si.SIScorecardError, match="sign_in"):
        _http.perform(cli, "/rest/v1/requests", method="GET", auth=True)
    assert len(http.calls) == 1  # the real request was never sent


def test_b6_fresh_token_is_not_renewed(http):
    import time

    cli = si.client(URL, "anon-key", access_token="t", refresh_token="r")
    cli._session.expires_at = time.time() + 3000
    http.reply(200, [])
    _http.perform(cli, "/rest/v1/requests", method="GET", auth=True)
    assert len(http.calls) == 1


# --- B7: time limit and retries ---------------------------------------------


def test_b7_time_limit_is_60_seconds(http):
    http.reply(200, [])
    _http.perform(anon(), "/rest/v1/x")
    assert _http.DEFAULT_TIMEOUT == 60
    assert http.last["timeout"] == 60


def test_b7_503_then_200_with_retry_makes_two_calls(http):
    http.reply(503, {"message": "down"})
    http.reply(200, [{"a": 1}])
    assert _http.perform(anon(), "/rest/v1/x", method="GET", retry=True) == [{"a": 1}]
    assert len(http.calls) == 2


def test_b7_three_503_make_three_calls_then_raise(http):
    for _ in range(4):
        http.reply(503, {"message": "down"})
    with pytest.raises(si.SIScorecardError, match="down") as exc:
        _http.perform(anon(), "/rest/v1/x", method="GET", retry=True)
    assert exc.value.status == 503
    assert len(http.calls) == 3


@pytest.mark.parametrize("status", [502, 504])
def test_b7_502_and_504_are_retried(http, status):
    http.reply(status, text="gateway")
    http.reply(200, [])
    _http.perform(anon(), "/rest/v1/x", method="GET", retry=True)
    assert len(http.calls) == 2


def test_b7_retry_false_makes_one_call(http):
    http.reply(503, {"message": "down"})
    http.reply(200, [])
    with pytest.raises(si.SIScorecardError):
        _http.perform(anon(), "/rest/v1/x", method="GET", retry=False)
    assert len(http.calls) == 1


def test_b7_429_and_other_statuses_are_not_retried(http):
    for status in (429, 500, 404):
        http.calls.clear()
        http.reply(status, {"message": "no"})
        http.reply(200, [])
        with pytest.raises(si.SIScorecardError):
            _http.perform(anon(), "/rest/v1/x", method="GET", retry=True)
        assert len(http.calls) == 1
        http.queue.clear()


def test_b7_timeout_is_not_retried(http):
    http.fail(requests.Timeout("slow"))
    http.reply(200, [])
    with pytest.raises(si.SIScorecardError, match="slow"):
        _http.perform(anon(), "/rest/v1/x", method="GET", retry=True)
    assert len(http.calls) == 1


def test_b7_connection_error_is_retried(http):
    http.fail(requests.ConnectionError("reset"))
    http.reply(200, [{"ok": True}])
    assert _http.perform(anon(), "/rest/v1/x", method="GET", retry=True) == [{"ok": True}]
    assert len(http.calls) == 2

    http.calls.clear()
    for _ in range(3):
        http.fail(requests.ConnectionError("reset"))
    with pytest.raises(si.SIScorecardError, match="reset"):
        _http.perform(anon(), "/rest/v1/x", method="GET", retry=True)
    assert len(http.calls) == 3


def test_b7_sign_in_is_never_retried_even_with_retry_true(http):
    http.reply(503, {"message": "down"})
    http.reply(200, {})
    with pytest.raises(si.SIScorecardError):
        _http.perform(anon(), "/auth/v1/token", params={"grant_type": "password"}, retry=True)
    assert len(http.calls) == 1


def test_internal_get_themes_posts_to_rpc(http):
    http.reply(200, [{"theme": i, "type": f"t{i}"} for i in range(5)])
    df = _get_themes(anon())
    assert len(df) == 5
    assert http.last["url"].endswith("/rest/v1/rpc/fn_get_themes")
