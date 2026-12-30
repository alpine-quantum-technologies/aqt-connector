"""Integration tests for JWT validation against a local JWKS server."""

import json
import time

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from pytest_httpserver import HTTPServer

from aqt_connector._infrastructure.access_token_verifier import AccessTokenVerifier, AccessTokenVerifierConfig
from aqt_connector.exceptions import TokenValidationError

pytestmark = pytest.mark.simulated


@pytest.fixture(scope="module")
def signing_key() -> rsa.RSAPrivateKey:
    """Provide a signing key whose public key is served locally."""
    return rsa.generate_private_key(public_exponent=65537, key_size=2048)


@pytest.fixture()
def claims() -> dict:
    """Provide valid access-token claims with API and userinfo audiences."""
    now = int(time.time())
    return {
        "iss": "https://issuer.example/",
        "sub": "test-user",
        "aud": ["https://api.example/", "https://issuer.example/userinfo"],
        "azp": "device-client-id",
        "iat": now,
        "exp": now + 3600,
    }


@pytest.fixture()
def verifier(*, httpserver: HTTPServer, signing_key: rsa.RSAPrivateKey) -> AccessTokenVerifier:
    """Provide a verifier configured for the local server's JWKS."""
    jwk = json.loads(jwt.algorithms.RSAAlgorithm.to_jwk(signing_key.public_key()))
    jwk.update({"kid": "test-key", "use": "sig", "alg": "RS256"})
    httpserver.expect_request("/jwks").respond_with_json({"keys": [jwk]})
    return AccessTokenVerifier(
        AccessTokenVerifierConfig(
            jwks_url=httpserver.url_for("/jwks"),
            expected_issuer="https://issuer.example/",
            allowed_audiences=["https://api.example/"],
        )
    )


def test_it_accepts_multiple_audiences_with_the_client_as_authorized_party(
    *, verifier: AccessTokenVerifier, signing_key: rsa.RSAPrivateKey, claims: dict
) -> None:
    """It should accept a signed API access token whose authorized party is the device client."""
    token = jwt.encode(claims, signing_key, algorithm="RS256", headers={"kid": "test-key"})

    verified_token = verifier.verify_access_token(token)

    assert verified_token == token


@pytest.mark.parametrize(
    "invalid_claims",
    [
        {"aud": ["https://other-api.example/", "https://issuer.example/userinfo"]},
        {"iss": "https://other-issuer.example/"},
        {"exp": 0},
        {"iat": 2**53},
        {"nbf": 2**53},
        {"sub": 123},
    ],
)
def test_it_rejects_invalid_access_token_claims(
    *, verifier: AccessTokenVerifier, signing_key: rsa.RSAPrivateKey, claims: dict, invalid_claims: dict
) -> None:
    """It should reject invalid audience, issuer, expiration, issue time, activation time, or subject claims."""
    token = jwt.encode(claims | invalid_claims, signing_key, algorithm="RS256", headers={"kid": "test-key"})

    with pytest.raises(TokenValidationError):
        verifier.verify_access_token(token)


@pytest.mark.parametrize("missing_claim", ["iss", "sub", "aud", "exp", "iat"])
def test_it_rejects_missing_required_claims(
    *, verifier: AccessTokenVerifier, signing_key: rsa.RSAPrivateKey, claims: dict, missing_claim: str
) -> None:
    """It should reject a signed access token missing a required claim."""
    claims.pop(missing_claim)
    token = jwt.encode(claims, signing_key, algorithm="RS256", headers={"kid": "test-key"})

    with pytest.raises(TokenValidationError):
        verifier.verify_access_token(token)


def test_it_rejects_an_invalid_signature(*, verifier: AccessTokenVerifier, claims: dict) -> None:
    """It should reject a token signed with a key different from the trusted public key."""
    other_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    token = jwt.encode(claims, other_key, algorithm="RS256", headers={"kid": "test-key"})

    with pytest.raises(TokenValidationError):
        verifier.verify_access_token(token)


def test_it_rejects_an_unexpected_algorithm(*, verifier: AccessTokenVerifier, claims: dict) -> None:
    """It should reject a token signed with an algorithm other than RS256."""
    token = jwt.encode(claims, "test-secret" * 4, algorithm="HS256", headers={"kid": "test-key"})

    with pytest.raises(TokenValidationError):
        verifier.verify_access_token(token)


def test_it_rejects_an_unknown_key(
    *, verifier: AccessTokenVerifier, signing_key: rsa.RSAPrivateKey, claims: dict
) -> None:
    """It should reject tokens whose signing key is absent from the trusted JWKS."""
    token = jwt.encode(claims, signing_key, algorithm="RS256", headers={"kid": "unknown-key"})

    with pytest.raises(TokenValidationError):
        verifier.verify_access_token(token)
