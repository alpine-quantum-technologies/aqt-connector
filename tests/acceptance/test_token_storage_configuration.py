"""Acceptance tests for configuring credential persistence."""

import io

from aqt_connector import ArnicaApp, ArnicaConfig, log_in


def test_environment_disables_persistence_of_access_and_refresh_tokens(
    arnica_app, auth_server, make_jwt, monkeypatch, tmp_path
) -> None:
    """Disabling storage through the environment should prevent both token files from being written."""
    (tmp_path / "config").write_text("[default]\nstore_access_token = true\n")
    monkeypatch.setenv("AQT_STORE_ACCESS_TOKEN", "false")
    config = ArnicaConfig(tmp_path)
    config.arnica_url = arnica_app.config.arnica_url
    config.oidc_config = arnica_app.config.oidc_config
    expected_token = make_jwt()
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
            "id_token": expected_token,
            "access_token": expected_token,
            "refresh_token": "test-refresh-token",
            "token_type": "Bearer",
        }
    )

    with ArnicaApp(config) as app:
        result = log_in(app, stdout=io.StringIO())

    assert result == expected_token
    assert not (tmp_path / "access_token").exists()
    assert not (tmp_path / "refresh_token").exists()
