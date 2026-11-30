import math
import sys
from collections.abc import Callable
from typing import TextIO
from uuid import UUID

from aqt_connector._arnica_app import ArnicaApp
from aqt_connector.exceptions import NotAuthenticatedError
from aqt_connector.models.arnica.request_bodies.jobs import QuantumCircuits
from aqt_connector.models.arnica.response_bodies.jobs import (
    FinalJobState,
    JobState,
    NonFinalJobState,
    SubmitJobResponse,
)


def submit_job(
    app: ArnicaApp,
    workspace_id: str,
    resource_id: str,
    circuits: QuantumCircuits,
    *,
    label: str | None = None,
    api_token: str | None = None,
) -> SubmitJobResponse:
    """Submit a job to the Arnica API.

    Args:
        app (ArnicaApp): the application instance.
        workspace_id (str): the ID of the workspace to submit the job to.
        resource_id (str): the ID of the resource to submit the job to.
        circuits (QuantumCircuits): the quantum circuits to submit as part of the job.
        label (str | None, optional): an optional label for the job. Defaults to None.
        api_token (str | None, optional): a static API token to use for authentication. This will be used
            in place of any token retrieved when logging in. A non-empty value bypasses local token lookup,
            refresh, and storage. Defaults to None.

    Raises:
        AuthenticationError: If authentication with a stored refresh token fails.
        TokenValidationError: If the refreshed access token is invalid.
        OSError: If a token file cannot be read or written, including permission errors or a missing storage directory.
        NotAuthenticatedError: If no access token is available or the server rejects the token.
        RequestError: If there is a network-related error during the request.
        WorkspaceIDError: If the provided workspace ID is invalid.
        ResourceIDError: If the provided resource ID is invalid.
        ValueError: If the request data is invalid.
        UnknownServerError: If the Arnica API encounters an internal error or returns an invalid response.
        RuntimeError: If the Arnica API returns an unexpected HTTP status.

    Returns:
        SubmitJobResponse: metadata about the submitted job, including its job ID.
    """
    token = api_token or app.auth_service.get_or_refresh_access_token(app.config.store_access_token)
    if not token:
        raise NotAuthenticatedError("User not authenticated. Please log in.")
    return app.job_service.submit_job(token, workspace_id, resource_id, circuits, label=label)


def fetch_job_state(app: ArnicaApp, job_id: UUID, *, api_token: str | None = None) -> JobState:
    """Fetch the state of a job.

    Args:
        app (ArnicaApp): the application instance.
        job_id (UUID): the unique identifier of the job.
        api_token (str | None, optional): a static API token to use for authentication. This will be used
            in place of any token retrieved when logging in. A non-empty value bypasses local token lookup,
            refresh, and storage. Defaults to None.

    Raises:
        AuthenticationError: If authentication with a stored refresh token fails.
        TokenValidationError: If the refreshed access token is invalid.
        OSError: If a token file cannot be read or written, including permission errors or a missing storage directory.
        NotAuthenticatedError: If no access token is available or the server rejects the token.
        RequestError: If there is a network-related error during the request.
        JobNotFoundError: If the job with the specified ID does not exist.
        JobExpiredError: If the job has expired.
        InvalidJobIDError: If the provided job ID is not valid.
        UnknownServerError: If the Arnica API encounters an internal error or returns an invalid response.
        RuntimeError: If the Arnica API returns an unexpected HTTP status.

    Returns:
        JobState: the state of the job.
    """
    token = api_token or app.auth_service.get_or_refresh_access_token(app.config.store_access_token)
    if not token:
        raise NotAuthenticatedError("User not authenticated. Please log in.")
    if api_token:
        return app.job_service.fetch_job_state(token, job_id)

    try:
        return app.job_service.fetch_job_state(token, job_id)
    except NotAuthenticatedError:
        refreshed = app.auth_service.get_or_refresh_access_token(app.config.store_access_token, force_refresh=True)
        if not refreshed or refreshed == token:
            raise
        return app.job_service.fetch_job_state(refreshed, job_id)


def wait_for_final_state(
    app: ArnicaApp,
    job_id: UUID,
    *,
    api_token: str | None = None,
    query_interval_seconds: float = 1.0,
    max_attempts: int = 600,
    out: TextIO = sys.stdout,
    report_state: Callable[[NonFinalJobState], None] | None = None,
) -> FinalJobState:
    """Wait for a job to reach a final state.

    Polls the job state until it reaches a finished state or the maximum number of attempts is reached. A finished
    state includes jobs that have succeeded, failed, or been cancelled. Network-related failures
    are reported to out and retried within max_attempts. A timeout reflects the number of attempts, not a
    fixed elapsed-time limit.

    Args:
        app (ArnicaApp): the application instance.
        job_id (UUID): the unique identifier of the job.
        api_token (str | None, optional): a static API token to use for authentication. This will be used
            in place of any token retrieved when logging in. A non-empty value bypasses local token lookup,
            refresh, and storage. Defaults to None.
        query_interval_seconds (float, optional): The base interval between job state queries. Defaults to 1.0.
            Must be finite and non-negative; zero disables waiting between polls.
        max_attempts (int, optional): The maximum number of attempts to query the job state. Defaults to 600.
            Must be at least 1.
        out (TextIO, optional): text stream to send output to. Defaults to sys.stdout.
        report_state (Callable[[NonFinalJobState], None], optional): Callable to report state.

    Raises:
        AuthenticationError: If authentication with a stored refresh token fails.
        TokenValidationError: If the refreshed access token is invalid.
        OSError: If a token file cannot be read or written, or out cannot be written to. This includes
            permission errors and a missing storage directory when saving tokens.
        NotAuthenticatedError: If no access token is available or the server rejects the token.
        JobNotFoundError: If the job with the specified ID does not exist.
        JobExpiredError: If the job has expired.
        InvalidJobIDError: If the provided job ID is not valid.
        UnknownServerError: If the Arnica API encounters an internal error or returns an invalid response.
        RuntimeError: If the Arnica API returns an unexpected HTTP status.
        TimeoutError: If the job has not reached a final state after max_attempts polling attempts.
        ValueError: If max_attempts is less than 1, query_interval_seconds is negative or nonfinite, or out is closed.

    Returns:
        FinalJobState: the final state of the job.
    """
    if max_attempts < 1:
        raise ValueError("max_attempts must be at least 1")
    if not math.isfinite(query_interval_seconds) or query_interval_seconds < 0:
        raise ValueError("query_interval_seconds must be finite and non-negative")

    token = api_token or app.auth_service.get_or_refresh_access_token(app.config.store_access_token)
    if not token:
        raise NotAuthenticatedError("User not authenticated. Please log in.")

    # User-managed token provided, don't attempt to refresh
    if api_token:
        return app.job_service.wait_for_result(
            token,
            job_id,
            query_interval_seconds=query_interval_seconds,
            max_attempts=max_attempts,
            out=out,
            report_state=report_state,
        )

    return app.job_service.wait_for_result(
        token,
        job_id,
        query_interval_seconds=query_interval_seconds,
        max_attempts=max_attempts,
        out=out,
        report_state=report_state,
        refresh_token=lambda: app.auth_service.get_or_refresh_access_token(
            app.config.store_access_token, force_refresh=True
        ),
    )
