"""Acceptance tests for the API token contract across a device session."""

import io
import time
from pathlib import Path
from urllib.parse import urlencode

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from pytest_httpserver import HTTPServer

from aqt_connector import get_access_token, log_in
from aqt_connector._arnica_app import ArnicaApp
from tests.acceptance.conftest import TEST_DEVICE_CLIENT_ID, TEST_KID, JWTFactory

pytestmark = pytest.mark.simulated


@pytest.fixture()
def device_tokens(*, arnica_app: ArnicaApp, auth_server: HTTPServer, make_jwt: JWTFactory) -> dict[str, str]:
    """Serve distinct ID and API access tokens for a successful device login."""
    tokens = {
        "id_token": make_jwt(audience=TEST_DEVICE_CLIENT_ID),
        "access_token": make_jwt(audience=arnica_app.config.oidc_config.audience),
        "refresh_token": "initial-refresh-token",
    }
    auth_server.expect_ordered_request("/oauth/device/code", method="POST").respond_with_json(
        {
            "verification_uri_complete": "https://auth.example.com/activate?user_code=TEST-1234",
            "user_code": "TEST-1234",
            "device_code": "test-device-code",
            "interval": 0,
        }
    )
    auth_server.expect_ordered_request(
        "/oauth/token",
        method="POST",
        data=urlencode(
            {
                "grant_type": "urn:ietf:params:oauth:grant-type:device_code",
                "device_code": "test-device-code",
                "client_id": TEST_DEVICE_CLIENT_ID,
            }
        ),
    ).respond_with_json(tokens)
    return tokens


def test_device_login_returns_and_stores_the_api_access_token(
    *, arnica_app: ArnicaApp, tmp_path: Path, device_tokens: dict[str, str]
) -> None:
    """Device login should return and persist the access token when ID and access tokens differ."""
    arnica_app.config.store_access_token = True

    token = log_in(arnica_app, stdout=io.StringIO())

    assert token == device_tokens["access_token"]
    assert (tmp_path / "access_token").read_text() == device_tokens["access_token"]
    assert (tmp_path / "refresh_token").read_text() == device_tokens["refresh_token"]
    assert get_access_token(arnica_app) == device_tokens["access_token"]


def test_device_session_renews_and_stores_the_api_access_token(
    *,
    arnica_app: ArnicaApp,
    auth_server: HTTPServer,
    tmp_path: Path,
    device_tokens: dict[str, str],
    rsa_private_key: rsa.RSAPrivateKey,
) -> None:
    """A device session should refresh its API access token and persist the rotated tokens."""
    arnica_app.config.store_access_token = True
    log_in(arnica_app, stdout=io.StringIO())
    # A missing cached access token requires renewal using the stored refresh token.
    (tmp_path / "access_token").unlink()
    now = int(time.time())
    renewed_token = jwt.encode(
        {
            "iss": arnica_app.config.oidc_config.issuer,
            "aud": arnica_app.config.oidc_config.audience,
            "sub": "acceptance-test|user",
            "iat": now,
            "exp": now + 3600,
            "jti": "renewed-access-token",
        },
        rsa_private_key,
        algorithm="RS256",
        headers={"kid": TEST_KID},
    )
    auth_server.expect_ordered_request(
        "/oauth/token",
        method="POST",
        data=urlencode(
            {
                "client_id": TEST_DEVICE_CLIENT_ID,
                "grant_type": "refresh_token",
                "refresh_token": device_tokens["refresh_token"],
            }
        ),
    ).respond_with_json(
        {
            "id_token": device_tokens["id_token"],
            "access_token": renewed_token,
            "refresh_token": "rotated-refresh-token",
        }
    )

    token = get_access_token(arnica_app)

    assert token == renewed_token
    assert (tmp_path / "access_token").read_text() == renewed_token
    assert (tmp_path / "refresh_token").read_text() == "rotated-refresh-token"
    assert get_access_token(arnica_app) == renewed_token
