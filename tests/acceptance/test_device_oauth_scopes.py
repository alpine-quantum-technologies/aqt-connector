"""Acceptance tests for device sessions using only API access and refresh tokens."""

import io
from pathlib import Path
from urllib.parse import urlencode

import pytest
from pytest_httpserver import HTTPServer

from aqt_connector import get_access_token, get_workspaces, log_in
from aqt_connector._arnica_app import ArnicaApp
from tests.acceptance.conftest import TEST_DEVICE_CLIENT_ID, JWTFactory

pytestmark = pytest.mark.simulated


def test_device_login_requests_only_offline_access_for_the_configured_api(
    *, arnica_app: ArnicaApp, auth_server: HTTPServer, arnica_server: HTTPServer, make_jwt: JWTFactory, tmp_path: Path
) -> None:
    """Device login should request only offline access and use the API access token without an ID token."""
    arnica_app.config.store_access_token = True
    expected_token = make_jwt(audience=arnica_app.config.oidc_config.audience)
    auth_server.expect_ordered_request("/oauth/device/code", method="POST").respond_with_json(
        {
            "verification_uri_complete": "https://auth.example.com/activate?user_code=TEST-1234",
            "user_code": "TEST-1234",
            "device_code": "test-device-code",
            "interval": 0,
        }
    )
    auth_server.expect_ordered_request("/oauth/token", method="POST").respond_with_json(
        {"access_token": expected_token, "refresh_token": "initial-refresh-token"}
    )
    arnica_server.expect_ordered_request(
        "/v1/workspaces", method="GET", headers={"Authorization": f"Bearer {expected_token}"}
    ).respond_with_json([])

    token = log_in(arnica_app, stdout=io.StringIO())
    stored_token = get_access_token(arnica_app)
    workspaces = get_workspaces(arnica_app)

    device_request = auth_server.log[0][0]
    assert device_request.form["scope"] == "offline_access"
    assert device_request.form["audience"] == arnica_app.config.oidc_config.audience
    assert device_request.form["client_id"] == TEST_DEVICE_CLIENT_ID
    assert token == expected_token
    assert stored_token == expected_token
    assert (tmp_path / "access_token").read_text() == expected_token
    assert (tmp_path / "refresh_token").read_text() == "initial-refresh-token"
    assert workspaces == []


def test_device_session_uses_a_refreshed_api_access_token_without_an_id_token(
    *, arnica_app: ArnicaApp, auth_server: HTTPServer, arnica_server: HTTPServer, make_jwt: JWTFactory, tmp_path: Path
) -> None:
    """Session renewal should store and use the API access token when no ID token is returned."""
    arnica_app.config.store_access_token = True
    expected_token = make_jwt(audience=arnica_app.config.oidc_config.audience)
    (tmp_path / "refresh_token").write_text("initial-refresh-token")
    auth_server.expect_ordered_request(
        "/oauth/token",
        method="POST",
        data=urlencode(
            {
                "client_id": TEST_DEVICE_CLIENT_ID,
                "grant_type": "refresh_token",
                "refresh_token": "initial-refresh-token",
            }
        ),
    ).respond_with_json({"access_token": expected_token, "refresh_token": "rotated-refresh-token"})
    arnica_server.expect_ordered_request(
        "/v1/workspaces", method="GET", headers={"Authorization": f"Bearer {expected_token}"}
    ).respond_with_json([])

    token = get_access_token(arnica_app)
    workspaces = get_workspaces(arnica_app)

    assert token == expected_token
    assert (tmp_path / "access_token").read_text() == expected_token
    assert (tmp_path / "refresh_token").read_text() == "rotated-refresh-token"
    assert workspaces == []
