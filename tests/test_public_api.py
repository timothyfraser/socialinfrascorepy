import inspect

import socialinfrascorepy as si


def test_public_api_symbols_present():
    expected = {
        "SIClient",
        "SIScorecardError",
        "client",
        "sign_up",
        "sign_in",
        "send_password_reset",
        "delete_account",
        "search_locations",
        "get_boundary_by_location_id",
        "get_boundary_by_area_id",
        "get_boundary_by_place_name",
        "get_scorecard",
        "get_sites",
        "submit_request",
        "get_request_status",
        "get_requests",
        "get_usage",
        "get_remaining_queries",
    }
    assert set(si.__all__) == expected
    assert len(si.__all__) == len(expected)


def test_removed_symbols_absent():
    # Accounts are free; there are no subscription tiers to change.
    for name in (
        "change_subscription",
        "get_subscription",
        "get_boundary_by_osm_id",
        "get_themes",
        "get_theme_keywords",
    ):
        assert name not in si.__all__
        assert not hasattr(si, name), name


def test_version_is_current():
    assert si.__version__ == "0.3.0"


def test_function_signatures_match_contract():
    expected = {
        "client": [
            "supabase_url",
            "anon_key",
            "access_token",
            "refresh_token",
            "api_url",
        ],
        "sign_up": ["client", "email", "password", "name"],
        "sign_in": ["client", "email", "password"],
        "send_password_reset": ["client", "email"],
        "delete_account": ["client"],
        "search_locations": ["client", "query", "country", "state", "limit"],
        "get_boundary_by_location_id": ["client", "location_id"],
        "get_boundary_by_area_id": ["client", "area_id"],
        "get_boundary_by_place_name": ["client", "query", "country", "state"],
        "get_scorecard": ["client", "location_id", "limit", "offset"],
        "get_sites": ["client", "location_id", "limit"],
        "submit_request": [
            "client",
            "geometry",
            "name",
            "display_name",
            "place_name",
            "country",
            "state",
        ],
        "get_request_status": ["client", "request_id"],
        "get_requests": ["client", "limit", "offset"],
        "get_usage": ["client", "start_date", "end_date"],
        "get_remaining_queries": ["client"],
    }

    for name, params in expected.items():
        sig = inspect.signature(getattr(si, name))
        assert list(sig.parameters.keys()) == params


def test_google_era_helpers_are_not_public():
    assert "get_themes" not in si.__all__
    assert "get_theme_keywords" not in si.__all__
    assert not hasattr(si._themes, "get_themes")
    assert not hasattr(si._themes, "get_theme_keywords")
    assert callable(si._themes._get_themes)
    assert callable(si._themes._get_theme_keywords)


def test_no_google_wording_in_docstrings():
    import pkgutil

    for mod in pkgutil.iter_modules(si.__path__):
        m = __import__(f"socialinfrascorepy.{mod.name}", fromlist=["x"])
        for name, obj in vars(m).items():
            doc = getattr(obj, "__doc__", None) or ""
            assert "google" not in doc.lower(), f"{mod.name}.{name}"
        assert "google" not in (m.__doc__ or "").lower()
