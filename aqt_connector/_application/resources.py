from aqt_connector._arnica_app import ArnicaApp
from aqt_connector.exceptions import NotAuthenticatedError
from aqt_connector.models.arnica.response_bodies.resources import ResourceDetails


def get_resource_details(app: ArnicaApp, resource_id: str, *, api_token: str | None = None) -> ResourceDetails:
    """Get details for an Arnica resource.

    Args:
        app (ArnicaApp): the application instance.
        resource_id (str): the ID of the resource to query.
        api_token (str | None, optional): a static API token to use for authentication. This will be used
            in place of any token retrieved when logging in. A non-empty value bypasses local token lookup,
            refresh, and storage. Defaults to None.

    Raises:
        AuthenticationError: If authentication with a stored refresh token fails.
        TokenValidationError: If the refreshed access token is invalid.
        OSError: If a token file cannot be read or written, including permission errors or a missing storage directory.
        NotAuthenticatedError: If no access token is available or the server rejects the token.
        RequestError: If there is a network-related error during the request.
        ResourceIDError: If the provided resource ID is invalid or unavailable.
        UnknownServerError: If the Arnica API encounters an internal error or returns an invalid response.
        ValueError: If the provided resource ID is invalid.
        RuntimeError: If the Arnica API returns an unexpected HTTP status.

    Returns:
        ResourceDetails: details about the requested resource.
    """
    token = api_token or app.auth_service.get_or_refresh_access_token(app.config.store_access_token)
    if not token:
        raise NotAuthenticatedError("User not authenticated. Please log in.")
    return app.resource_service.get_resource_details(token, resource_id)
