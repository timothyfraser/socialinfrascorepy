import pytest

import socialinfrascorepy as si
from socialinfrascorepy._utils import _as_dataframe, _clamp_limit


def test_client_strips_url_and_requires_strings():
    c = si.client("https://demo.supabase.co///", "anon-key")
    assert c.supabase_url == "https://demo.supabase.co"

    with pytest.raises(si.SIScorecardError):
        si.client("", "anon-key")
    with pytest.raises(si.SIScorecardError):
        si.client("https://demo.supabase.co", "")


def test_client_defaults_and_precedence(monkeypatch):
    from socialinfrascorepy._client import DEFAULT_ANON_KEY, DEFAULT_SUPABASE_URL

    monkeypatch.delenv("SUPABASE_URL", raising=False)
    monkeypatch.delenv("SUPABASE_ANON_KEY", raising=False)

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
