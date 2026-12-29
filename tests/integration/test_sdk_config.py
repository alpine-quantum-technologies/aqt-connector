import os

import pytest

from aqt_connector._sdk_config import ArnicaConfig


def test_it_loads_config_from_the_config_file(tmp_path) -> None:
    p = tmp_path / "config"
    p.write_text('default.client_id = "JOEISTHEBEST"')

    config = ArnicaConfig(tmp_path)

    assert config.client_id == "JOEISTHEBEST"


def test_it_loads_config_from_env_variables(monkeypatch, tmp_path) -> None:
    expected_value = "JOEISTHEBEST"
    monkeypatch.setenv("AQT_CLIENT_ID", expected_value)

    config = ArnicaConfig(tmp_path)

    assert config.client_id == expected_value


def test_it_removes_aqt_prefix_from_env_var_names(monkeypatch, tmp_path) -> None:
    for k in os.environ:
        monkeypatch.delenv(k)
    monkeypatch.setenv("AQT_STORE_ACCESS_TOKEN", "true")

    config = ArnicaConfig(tmp_path)

    assert config.store_access_token is True


def test_env_config_overwrites_file_config(tmp_path, monkeypatch) -> None:
    p = tmp_path / "config"
    p.write_text('default.client_id = "JOEISNOTTHEBEST"')
    expected_value = "JOEISTHEBEST"
    monkeypatch.setenv("AQT_CLIENT_ID", expected_value)

    config = ArnicaConfig(tmp_path)

    assert config.client_id == expected_value


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("true", True),
        ("false", False),
        ("yes", True),
        ("no", False),
        ("on", True),
        ("off", False),
        ("1", True),
        ("0", False),
        (" TRUE ", True),
        (" FaLsE ", False),
    ],
)
def test_it_parses_token_storage_boolean_from_environment(monkeypatch, tmp_path, value, expected) -> None:
    """Environment values should explicitly enable or disable token storage."""
    monkeypatch.setenv("AQT_STORE_ACCESS_TOKEN", value)

    config = ArnicaConfig(tmp_path)

    assert config.store_access_token is expected


@pytest.mark.parametrize(("value", "expected"), [("true", True), ("false", False)])
def test_it_preserves_native_toml_booleans(monkeypatch, tmp_path, value, expected) -> None:
    """Native TOML booleans should control token storage without string conversion."""
    monkeypatch.delenv("AQT_STORE_ACCESS_TOKEN", raising=False)
    (tmp_path / "config").write_text(f"store_access_token = {value}\n")

    config = ArnicaConfig(tmp_path)

    assert config.store_access_token is expected


@pytest.mark.parametrize("value", ["", "maybe", "falsee", "2"])
def test_it_rejects_invalid_environment_token_storage_values(monkeypatch, tmp_path, value) -> None:
    """Invalid environment values should raise a clear error instead of enabling persistence."""
    monkeypatch.setenv("AQT_STORE_ACCESS_TOKEN", value)

    with pytest.raises(ValueError, match="store_access_token"):
        ArnicaConfig(tmp_path)


@pytest.mark.parametrize("value", ["0", "1", "[]", "{}"])
def test_it_rejects_non_boolean_toml_token_storage_values(monkeypatch, tmp_path, value) -> None:
    """TOML numbers and containers should be rejected rather than interpreted as booleans."""
    monkeypatch.delenv("AQT_STORE_ACCESS_TOKEN", raising=False)
    (tmp_path / "config").write_text(f"store_access_token = {value}\n")

    with pytest.raises(ValueError, match="store_access_token"):
        ArnicaConfig(tmp_path)


def test_it_enables_token_storage_by_default(monkeypatch, tmp_path) -> None:
    """Missing configuration should preserve the enabled default."""
    monkeypatch.delenv("AQT_STORE_ACCESS_TOKEN", raising=False)

    config = ArnicaConfig(tmp_path)

    assert config.store_access_token is True
