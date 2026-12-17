import pytest

import socialinfrascorepy as si

URL = "https://demo.supabase.co"


def anon():
    return si.client(URL, "anon-key")


def test_b8_sign_up_sends_data_display_name_and_reads_top_level_token(http):
    http.reply(200, {
        "id": "u1", "email": "a@b.co",
        "access_token": "tok", "refresh_token": "ref", "expires_in": 3600,
    })
    cli = anon()
    out = si.sign_up(cli, "a@b.co", "pw-secret", name="Ann")

    call = http.last
    assert call["url"] == f"{URL}/auth/v1/signup"
    assert call["json"] == {
        "email": "a@b.co", "password": "pw-secret", "data": {"display_name": "Ann"},
    }
    assert "options" not in call["json"]
    assert out["client"].access_token == "tok"
    assert cli.access_token == "tok" and cli.refresh_token == "ref"
    assert out["session"]["access_token"] == "tok"
    assert "Check your email" not in out["message"]


def test_b8_sign_up_without_token_returns_and_says_check_email(http):
    http.reply(200, {"id": "u1", "email": "a@b.co", "confirmation_sent_at": "2026-12-17T00:00:00Z"})
    cli = anon()
    out = si.sign_up(cli, "a@b.co", "pw-secret")

    assert "data" not in http.last["json"]
    assert cli.access_token is None
    assert out["session"] == {}
    assert "Check your email to confirm your account, then call sign_in()." in out["message"]


def test_b8_send_password_reset_with_email_works_signed_out(http):
    http.reply(200, {})
    si.send_password_reset(anon(), email="me@example.com")

    assert len(http.calls) == 1
    assert http.last["url"] == f"{URL}/auth/v1/recover"
    assert http.last["json"] == {"email": "me@example.com"}
    assert http.last["headers"]["Authorization"] == "Bearer anon-key"


def test_b8_send_password_reset_signed_out_without_email_names_email(http):
    with pytest.raises(si.SIScorecardError, match="email"):
        si.send_password_reset(anon())
    assert http.calls == []


def test_b8_send_password_reset_signed_in_uses_own_email(http):
    http.reply(200, {"email": "me@example.com"})  # GET /auth/v1/user
    http.reply(200, {})
    cli = si.client(URL, "anon-key", access_token="tok")
    si.send_password_reset(cli)

    assert http.calls[0]["url"] == f"{URL}/auth/v1/user"
    assert http.calls[0]["headers"]["Authorization"] == "Bearer tok"
    assert http.last["json"] == {"email": "me@example.com"}


def test_sign_in_fills_the_callers_client_and_records_expiry(http):
    http.reply(200, {"access_token": "a", "refresh_token": "r", "expires_in": 3600})
    cli = anon()
    out = si.sign_in(cli, "me@example.com", "pw")

    assert out["client"] is cli
    assert (cli.access_token, cli.refresh_token) == ("a", "r")
    assert cli._session.expires_at is not None
    assert cli.email == "me@example.com"
    assert http.last["headers"]["Authorization"] == "Bearer anon-key"
