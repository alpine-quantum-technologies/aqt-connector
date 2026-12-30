"""Acceptance tests for Auth0 API access tokens with multiple audiences."""

import io
import time
from pathlib import Path

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from pytest_httpserver import HTTPServer

from aqt_connector import get_access_token, log_in
from aqt_connector._arnica_app import ArnicaApp
from tests.acceptance.conftest import TEST_DEVICE_CLIENT_ID, TEST_KID, JWTFactory

pytestmark = pytest.mark.simulated


@pytest.fixture()
def api_access_token(*, arnica_app: ArnicaApp, rsa_private_key: rsa.RSAPrivateKey) -> str:
    """Mint an Auth0-style access token for both the custom API and userinfo."""
    now = int(time.time())
    return jwt.encode(
        {
            "iss": arnica_app.config.oidc_config.issuer,
            "sub": "acceptance-test|user",
            "aud": [arnica_app.config.oidc_config.audience, arnica_app.config.oidc_config.issuer + "userinfo"],
            "azp": TEST_DEVICE_CLIENT_ID,
            "iat": now,
            "exp": now + 3600,
            "scope": "openid profile offline_access",
        },
        rsa_private_key,
        algorithm="RS256",
        headers={"kid": TEST_KID},
    )


def test_device_login_accepts_an_api_access_token_with_multiple_audiences(
    *,
    arnica_app: ArnicaApp,
    auth_server: HTTPServer,
    api_access_token: str,
    make_jwt: JWTFactory,
    tmp_path: Path,
) -> None:
    """Device login should accept API and userinfo audiences with the device client as authorized party."""
    auth_server.expect_ordered_request("/oauth/device/code", method="POST").respond_with_json(
        {
            "verification_uri_complete": "https://auth.example.com/activate?user_code=TEST-1234",
            "user_code": "TEST-1234",
            "device_code": "test-device-code",
            "interval": 0,
        }
    )
    auth_server.expect_ordered_request("/oauth/token", method="POST").respond_with_json(
        {
            "access_token": api_access_token,
            "id_token": make_jwt(),
            "refresh_token": "initial-refresh-token",
        }
    )

    token = log_in(arnica_app, stdout=io.StringIO())

    assert token == api_access_token
    assert (tmp_path / "access_token").read_text() == api_access_token
    assert get_access_token(arnica_app) == api_access_token


def test_device_session_accepts_a_refreshed_api_access_token_with_multiple_audiences(
    *, arnica_app: ArnicaApp, auth_server: HTTPServer, api_access_token: str, tmp_path: Path
) -> None:
    """Session renewal should accept and persist an access token for both the API and userinfo."""
    (tmp_path / "refresh_token").write_text("initial-refresh-token")
    auth_server.expect_ordered_request("/oauth/token", method="POST").respond_with_json(
        {"access_token": api_access_token, "refresh_token": "rotated-refresh-token"}
    )

    token = get_access_token(arnica_app)

    assert token == api_access_token
    assert (tmp_path / "access_token").read_text() == api_access_token
    assert (tmp_path / "refresh_token").read_text() == "rotated-refresh-token"
