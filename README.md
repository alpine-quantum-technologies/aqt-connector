# aqt-connector

[![License](https://img.shields.io/github/license/alpine-quantum-technologies/aqt-connector.svg?)](https://opensource.org/licenses/Apache-2.0) 

<img width="300px" alt="AQT logo" src="https://www.aqt.eu/wp-content/uploads/2025/07/Logo-AQT-Alpine-Quantum-Technologies.svg">

An SDK and lightweight CLI to authenticate with AQT's Arnica platform using OIDC (Auth0).

It supports:

- Device Authorization Flow (QR code + verification URL)
- Client Credentials Flow (machine-to-machine)
- Local token storage and verification against JWKS
- Simple Python API and a small CLI (via python -m aqt_connector)

Unless you were explicitly sent here, you probably want to instead use an AQT provider for another library, where this library
has already been integrated. We already have those for:
- Qiskit: https://github.com/qiskit-community/qiskit-aqt-provider
- Cirq: https://github.com/quantumlib/Cirq/tree/main/cirq-aqt
- Pennylane: https://github.com/PennyLaneAI/pennylane-aqt



## Requirements

- Python >= 3.10, < 3.16


## Installation

```bash
pip install aqt-connector
```


## Quickstart

### Python API
By obtaining an access token through one of the following methods, it will be verified and stored locally. The stored token is re-used in later `log_in` attempts and does thus not require you to authenticate again, unless the token has expired.

```python
from aqt_connector import ArnicaApp, ArnicaConfig, log_in, get_access_token

# Configure (use client credentials OR device flow)
config = ArnicaConfig()

# Option A: client credentials
# config.client_id = "YOUR_CLIENT_ID"
# config.client_secret = "YOUR_CLIENT_SECRET"

# Option B: device flow (no client credentials set)

# Optional: change base API URL
# config.arnica_url = "https://arnica.aqt.eu/api"

app = ArnicaApp(config)

# Acquire token (stored by default when obtained)
token = log_in(app)
print("Access token:", token[:10] + "…")

# Later, get current token (if still valid and stored)
maybe_token = get_access_token(app)
```

### CLI: log in

The CLI is exposed via the module entry point. Run:

```bash
python -m aqt_connector --help
python -m aqt_connector log-in
```

By default, this starts the device flow and prints a QR code and verification URL. Once you complete the flow in your browser, an API access token is obtained, verified, and stored locally.

Device authorization requests the configured API audience and only the `offline_access` scope, without requesting
ID tokens or user profile scopes. To receive a refresh token,
enable **Allow Offline Access** for that API and the **Refresh Token** grant for the device application in Auth0.

You can also provide client credentials (machine-to-machine):

```bash
python -m aqt_connector log-in \
    --client-id YOUR_CLIENT_ID \
    --client-secret YOUR_CLIENT_SECRET
```

Optional override of the Arnica API URL:

```bash
python -m aqt_connector log-in --arnica-url https://arnica.aqt.eu/api
```

Where are things stored?

- When using the CLI, configuration and the token are stored in your OS application directory for "aqt" (e.g. Linux: ~/.config/aqt; macOS: ~/Library/Application Support/aqt; Windows: %APPDATA%\aqt).
- Device login saves access and refresh tokens as `access_token` and `refresh_token` files in that directory.
- On POSIX systems (including Linux and macOS), saved token files use owner-only read/write permissions (`0600`), including existing files when overwritten. Windows access remains governed by directory and file ACLs.


## Configuration

The SDK loads configuration from two places, in this order of precedence (last wins):

1. A local config file at {app_dir}/config
2. Environment variables prefixed with AQT_

app_dir defaults to:

- Library usage (Python API): ~/.aqt
- CLI usage: your OS app directory for "aqt" (see Quickstart)

### Config file (TOML)

Create a file named config in the app_dir or a custom location which you then pass to the ArnicaConfig (`config = ArnicaConfig("~/myconfig")`). TOML dotted keys or tables are supported. Example:

```toml
[default]
arnica_url = "https://arnica.aqt.eu/api"
client_id = "YOUR_CLIENT_ID"
client_secret = "YOUR_CLIENT_SECRET"
store_access_token = true
```

Notes:

- store_access_token=true will persist the access token and, for device login, the refresh token to `{app_dir}/access_token` and `{app_dir}/refresh_token`
- To disable persistence, set store_access_token=false in this file

When the Arnica server rejects an access token while polling a job result, the SDK refreshes the token and retries that poll once. It can refresh again if a later poll expires, within the original polling attempt limit. User-provided API tokens are not refreshed.

If a stored refresh token is rejected during login, `log_in()` starts a fresh device or configured client-credentials login. You can remove `{app_dir}/refresh_token` manually if you need to discard the rejected credential.

### Environment variables

Environment variables use the AQT_ prefix and map to the same lowercase keys. Examples:

- AQT_ARNICA_URL
- AQT_CLIENT_ID
- AQT_CLIENT_SECRET
- AQT_STORE_ACCESS_TOKEN - set to `false` to disable persistence. Prefer the config file to disable persistence reliably (see notes above).

## Testing

Install the dependencies

```bash
uv sync --group test
```

Unit tests:

```bash
pytest -q tests/commit
```

Integration tests (require Auth0 test credentials and a browser via Playwright):

```bash
# Required environment variables
# AUTH0_TEST_TENANT_DOMAIN
# AUTH0_TEST_CLIENT_CREDENTIALS_AUDIENCE
# AUTH0_TEST_CLIENT_CREDENTIALS_CLIENT_ID
# AUTH0_TEST_CLIENT_CREDENTIALS_CLIENT_SECRET
# AUTH0_TEST_DEVICE_FLOW_CLIENT_ID
# AUTH0_TEST_DEVICE_FLOW_USER_EMAIL
# AUTH0_TEST_DEVICE_FLOW_USER_PASSWORD

pytest -q tests/integration
```


## Contributing

Issues and PRs are welcome. For local development, we use UV  to manage virtual environments and install the package:

```bash
uv sync  # includes dev tools by default
```

Run linters and tests before submitting changes.

```bash
uvx pyproject-fmt pyproject.toml --check
uvx ruff check
uvx typos
uvx ruff format --check
uv run mypy .
```


## License

Copyright (c) Alpine Quantum Technologies GmbH.

This software is licensed under the Apache License 2.0. See the [LICENSE file](LICENSE) for details.
