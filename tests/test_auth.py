import json
from unittest.mock import patch

import pytest

from kiro_usage import auth
from kiro_usage.exceptions import NotLoggedInError, TokenRefreshError, UnsupportedAuthMethodError


def write_json(path, data):
    with open(path, "w") as f:
        json.dump(data, f)


def test_load_cached_credentials_missing_token_file(tmp_path):
    with pytest.raises(NotLoggedInError):
        auth.load_cached_credentials(cache_dir=str(tmp_path))


def test_load_cached_credentials_unsupported_auth_method(tmp_path):
    write_json(
        tmp_path / "kiro-auth-token.json",
        {"authMethod": "GitHub", "clientIdHash": "abc"},
    )
    with pytest.raises(UnsupportedAuthMethodError):
        auth.load_cached_credentials(cache_dir=str(tmp_path))


def test_load_cached_credentials_missing_client_file(tmp_path):
    write_json(
        tmp_path / "kiro-auth-token.json",
        {"authMethod": "IdC", "clientIdHash": "missing-hash"},
    )
    with pytest.raises(NotLoggedInError):
        auth.load_cached_credentials(cache_dir=str(tmp_path))


def test_load_cached_credentials_success(tmp_path):
    write_json(
        tmp_path / "kiro-auth-token.json",
        {
            "authMethod": "IdC",
            "clientIdHash": "abc123",
            "refreshToken": "refresh-xyz",
            "region": "us-east-1",
        },
    )
    write_json(
        tmp_path / "abc123.json",
        {"clientId": "client-id-1", "clientSecret": "client-secret-1"},
    )
    creds = auth.load_cached_credentials(cache_dir=str(tmp_path))
    assert creds.client_id == "client-id-1"
    assert creds.client_secret == "client-secret-1"
    assert creds.refresh_token == "refresh-xyz"
    assert creds.region == "us-east-1"


def test_refresh_access_token_success():
    creds = auth.Credentials(
        region="us-east-1",
        client_id="cid",
        client_secret="secret",
        refresh_token="rtoken",
    )
    with patch("kiro_usage.auth.post_json", return_value=(200, {"accessToken": "new-token"})):
        token = auth.refresh_access_token(creds)
    assert token == "new-token"


def test_refresh_access_token_failure():
    creds = auth.Credentials(
        region="us-east-1",
        client_id="cid",
        client_secret="secret",
        refresh_token="rtoken",
    )
    with patch("kiro_usage.auth.post_json", return_value=(401, {"error": "invalid_grant"})):
        with pytest.raises(TokenRefreshError):
            auth.refresh_access_token(creds)
