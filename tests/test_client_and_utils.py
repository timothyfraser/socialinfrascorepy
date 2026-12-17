import pytest

import socialinfrascorepy as si
from socialinfrascorepy._utils import _as_dataframe, _clamp_limit

_SETTING_VARS = (
    "SI_SUPABASE_URL",
    "SI_SUPABASE_ANON_KEY",
    "SUPABASE_URL",
    "SUPABASE_ANON_KEY",
    "SI_API_URL",
)


@pytest.fixture(autouse=True)
def _clean_settings_env(monkeypatch):
    """Start every test with none of the settings variables set.

    Developers often have ``SUPABASE_URL`` / ``SUPABASE_ANON_KEY`` set for
    other projects; they must not leak into these tests.
    """
    for name in _SETTING_VARS:
        monkeypatch.delenv(name, raising=False)


def test_client_strips_url_and_requires_strings():
    c = si.client("https://demo.supabase.co///", "anon-key")
    assert c.supabase_url == "https://demo.supabase.co"

    with pytest.raises(si.SIScorecardError):
        si.client("", "anon-key")
    with pytest.raises(si.SIScorecardError):
        si.client("https://demo.supabase.co", "")


def test_client_defaults_and_precedence(monkeypatch):
    from socialinfrascorepy._client import DEFAULT_ANON_KEY, DEFAULT_SUPABASE_URL

    c = si.client()
    assert c.supabase_url == DEFAULT_SUPABASE_URL
    assert c.anon_key == DEFAULT_ANON_KEY

    monkeypatch.setenv("SUPABASE_URL", "https://env.supabase.co")
    monkeypatch.setenv("SUPABASE_ANON_KEY", "env-key")
    c = si.client()
    assert c.supabase_url == "https://env.supabase.co"
    assert c.anon_key == "env-key"

    c = si.client("https://arg.supabase.co", "arg-key")
    assert c.supabase_url == "https://arg.supabase.co"
    assert c.anon_key == "arg-key"


def test_clamp_limit_behavior():
    assert _clamp_limit(5, max_limit=10) == 5
    assert _clamp_limit(0, max_limit=10) == 1
    assert _clamp_limit(999, max_limit=10) == 10


def test_as_dataframe_shapes():
    assert _as_dataframe(None).empty
    assert _as_dataframe([]).empty

    df_dict = _as_dataframe({"a": 1})
    assert list(df_dict.columns) == ["a"]
    assert len(df_dict) == 1

    df_list = _as_dataframe([{"a": 1}, {"a": 2}])
    assert list(df_list["a"]) == [1, 2]


PUBLIC_URL = "https://annuvayiqynyksnzkpoy.supabase.co"
PUBLIC_KEY = "sb_publishable_SS0DtvFh990Zcj-6q7t4nw_VRdCF_Vb"


def test_client_defaults_to_public_project():
    c = si.client()
    assert c.supabase_url == PUBLIC_URL
    assert c.anon_key == PUBLIC_KEY
    assert c.access_token is None


def test_client_env_vars_override_defaults(monkeypatch):
    monkeypatch.setenv("SI_SUPABASE_URL", "https://self-hosted.example.com/")
    monkeypatch.setenv("SI_SUPABASE_ANON_KEY", "env-key")
    c = si.client()
    assert c.supabase_url == "https://self-hosted.example.com"
    assert c.anon_key == "env-key"


def test_client_empty_env_vars_fall_back_to_defaults(monkeypatch):
    monkeypatch.setenv("SI_SUPABASE_URL", "")
    monkeypatch.setenv("SI_SUPABASE_ANON_KEY", "")
    c = si.client()
    assert c.supabase_url == PUBLIC_URL
    assert c.anon_key == PUBLIC_KEY


def test_client_explicit_args_beat_env_and_positional_works(monkeypatch):
    monkeypatch.setenv("SI_SUPABASE_URL", "https://env.example.com")
    monkeypatch.setenv("SI_SUPABASE_ANON_KEY", "env-key")
    c = si.client("https://arg.example.com", "arg-key")
    assert (c.supabase_url, c.anon_key) == ("https://arg.example.com", "arg-key")
    c = si.client(anon_key="only-key")
    assert (c.supabase_url, c.anon_key) == ("https://env.example.com", "only-key")


# --- B10: settings precedence ---------------------------------------------


def test_b10_si_vars_win_over_legacy_pair(monkeypatch):
    monkeypatch.setenv("SI_SUPABASE_URL", "https://si.example.com")
    monkeypatch.setenv("SI_SUPABASE_ANON_KEY", "si-key")
    monkeypatch.setenv("SUPABASE_URL", "https://legacy.example.com")
    monkeypatch.setenv("SUPABASE_ANON_KEY", "legacy-key")
    c = si.client()
    assert (c.supabase_url, c.anon_key) == ("https://si.example.com", "si-key")


@pytest.mark.parametrize(
    "name, value",
    [
        ("SUPABASE_URL", "https://other-project.supabase.co"),
        ("SUPABASE_ANON_KEY", "other-project-key"),
    ],
)
def test_b10_one_legacy_variable_alone_is_ignored(monkeypatch, name, value):
    monkeypatch.setenv(name, value)
    c = si.client()
    assert (c.supabase_url, c.anon_key) == (PUBLIC_URL, PUBLIC_KEY)


def test_b10_legacy_variable_alone_with_empty_partner_is_ignored(monkeypatch):
    monkeypatch.setenv("SUPABASE_URL", "https://other-project.supabase.co")
    monkeypatch.setenv("SUPABASE_ANON_KEY", "   ")
    c = si.client()
    assert (c.supabase_url, c.anon_key) == (PUBLIC_URL, PUBLIC_KEY)


def test_b10_both_legacy_variables_together_are_used(monkeypatch):
    monkeypatch.setenv("SUPABASE_URL", "https://legacy.example.com/")
    monkeypatch.setenv("SUPABASE_ANON_KEY", "legacy-key")
    c = si.client()
    assert (c.supabase_url, c.anon_key) == ("https://legacy.example.com", "legacy-key")


def test_b10_one_si_variable_makes_legacy_pair_ignored_completely(monkeypatch):
    monkeypatch.setenv("SI_SUPABASE_URL", "https://si.example.com")
    monkeypatch.setenv("SUPABASE_URL", "https://legacy.example.com")
    monkeypatch.setenv("SUPABASE_ANON_KEY", "legacy-key")
    c = si.client()
    # URL from SI_, key NOT taken from the legacy pair: the built-in key.
    assert (c.supabase_url, c.anon_key) == ("https://si.example.com", PUBLIC_KEY)

    monkeypatch.delenv("SI_SUPABASE_URL")
    monkeypatch.setenv("SI_SUPABASE_ANON_KEY", "si-key")
    c = si.client()
    assert (c.supabase_url, c.anon_key) == (PUBLIC_URL, "si-key")


def test_client_token_arguments_and_shared_session():
    c = si.client("https://demo.supabase.co", "k", access_token="a", refresh_token="r")
    assert (c.access_token, c.refresh_token) == ("a", "r")
    c2 = si.client()
    assert c2.access_token is None and c2.refresh_token is None
    c2._session.access_token = "later"  # what sign_in / renewal do
    assert c2.access_token == "later"
    with pytest.raises(AttributeError):
        c2.access_token = "x"


def test_error_carries_status_and_retry_at_defaults():
    err = si.SIScorecardError("x", status_code=418)
    assert err.status == err.status_code == 418
    assert err.retry_at is None
    assert si.SIScorecardError("y").status is None


def test_b10_argument_beats_every_variable(monkeypatch):
    monkeypatch.setenv("SI_SUPABASE_URL", "https://si.example.com")
    monkeypatch.setenv("SI_SUPABASE_ANON_KEY", "si-key")
    monkeypatch.setenv("SUPABASE_URL", "https://legacy.example.com")
    monkeypatch.setenv("SUPABASE_ANON_KEY", "legacy-key")
    c = si.client("https://arg.example.com", "arg-key")
    assert (c.supabase_url, c.anon_key) == ("https://arg.example.com", "arg-key")
