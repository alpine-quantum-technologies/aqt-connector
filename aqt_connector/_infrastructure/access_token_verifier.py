from dataclasses import dataclass

import jwt

from aqt_connector.exceptions import TokenValidationError


@dataclass
class AccessTokenVerifierConfig:
    """Configuration for an instance of AccessTokenVerifier."""

    jwks_url: str
    expected_issuer: str
    allowed_audiences: list[str]


class AccessTokenVerifier:
    """A verifier for OIDC access tokens.

    Attributes:
        jwks_url (str): the URL for the token issuer's JWKS.
        expected_issuer (str): the expected *iss* claim of the token.
        allowed_audiences (list[str]): a list of possible *aud* claims that would be valid for
            the application.
    """

    def __init__(self, config: AccessTokenVerifierConfig) -> None:
        """Initialises the instance based on the given config.

        Args:
            config (AccessTokenVerifierConfig): Defines the config for the instance.
        """
        self.jwks_url = config.jwks_url
        self.issuer = config.expected_issuer
        self.allowed_audiences = config.allowed_audiences

    def verify_access_token(self, access_token: str) -> str:
        """Verifies an access token and its precedence.

        Args:
            access_token (str): The access token to validate.

        Raises:
            TokenValidationError: when the access token cannot be verified, or is invalid.

        Returns:
            The verified access token.
        """
        try:
            signing_key = jwt.PyJWKClient(self.jwks_url).get_signing_key_from_jwt(access_token)
            jwt.decode(
                access_token,
                signing_key.key,
                algorithms=["RS256"],
                issuer=self.issuer,
                audience=self.allowed_audiences,
                options={"require": ["iss", "sub", "aud", "exp", "iat"]},
            )
        except jwt.PyJWTError as error:
            raise TokenValidationError(str(error)) from error

        return access_token
