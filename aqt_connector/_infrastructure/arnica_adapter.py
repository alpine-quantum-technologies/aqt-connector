from uuid import UUID

import httpx
from pydantic import TypeAdapter, ValidationError

from aqt_connector.exceptions import (
    InvalidJobIDError,
    JobExpiredError,
    JobNotFoundError,
    NotAuthenticatedError,
    RequestError,
    ResourceIDError,
    UnknownServerError,
    WorkspaceIDError,
)
from aqt_connector.models.arnica.request_bodies.jobs import QuantumCircuits, SubmitJobRequest
from aqt_connector.models.arnica.response_bodies.jobs import JobState, ResultResponse, SubmitJobResponse
from aqt_connector.models.arnica.response_bodies.resources import ResourceDetails
from aqt_connector.models.arnica.response_bodies.workspaces import Workspace


class ArnicaAdapter:
    """Adapter for interacting with the Arnica API."""

    def __init__(self, base_url: str, *, http_client: httpx.Client | None = None) -> None:
        """Initialises the ArnicaAdapter with the given base URL and HTTP client.

        Args:
            base_url (str): The base URL of the Arnica API.
            http_client (httpx.Client | None, optional): The HTTP client to use. The adapter takes ownership of
                the client and closes it when :meth:`close` is called. Defaults to None.
        """
        self._base_url = base_url
        self._http_client = http_client if http_client is not None else httpx.Client()

    def close(self) -> None:
        """Closes the underlying HTTP client and releases its connection pool."""
        self._http_client.close()

    def get_resource_details(self, token: str, resource_id: str) -> ResourceDetails:
        """Fetches details for a resource from the Arnica API.

        Args:
            token (str): The authentication token to access the Arnica API.
            resource_id (str): The unique identifier of the resource.

        Raises:
            RequestError: If there is a network-related error during the request.
            NotAuthenticatedError: If the provided token is invalid or expired.
            ResourceIDError: If the provided resource ID is invalid or unavailable.
            ValueError: If the provided resource ID is invalid.
            UnknownServerError: If the Arnica API encounters an internal error or returns an invalid response.
            RuntimeError: If the Arnica API returns an unexpected HTTP status.

        Returns:
            ResourceDetails: Details for the requested resource.
        """
        endpoint_url = f"{self._base_url}/v1/resources/{resource_id}"

        try:
            response = self._http_client.get(endpoint_url, headers={"Authorization": f"Bearer {token}"})
            response.raise_for_status()
            return ResourceDetails.model_validate_json(response.text)

        except httpx.RequestError as exc:
            raise RequestError from exc

        except httpx.HTTPStatusError as exc:
            exception_map = {
                401: NotAuthenticatedError,
                403: ResourceIDError,
                422: ValueError,
                500: UnknownServerError,
            }
            if exc.response.status_code in exception_map:
                raise exception_map[exc.response.status_code] from exc
            raise RuntimeError from exc

        except ValidationError as exc:
            raise UnknownServerError from exc

    def get_workspaces(self, token: str) -> list[Workspace]:
        """Fetches the workspaces available to the user from the Arnica API.

        Args:
            token (str): The authentication token to access the Arnica API.

        Raises:
            RequestError: If there is a network-related error during the request.
            NotAuthenticatedError: If the provided token is invalid or expired.
            UnknownServerError: If the Arnica API encounters an internal error or returns an invalid response.
            RuntimeError: If the Arnica API returns an unexpected HTTP status.

        Returns:
            list[Workspace]: The workspaces available to the user.
        """
        endpoint_url = f"{self._base_url}/v1/workspaces"

        try:
            response = self._http_client.get(endpoint_url, headers={"Authorization": f"Bearer {token}"})
            response.raise_for_status()
            return TypeAdapter(list[Workspace]).validate_json(response.text)

        except httpx.RequestError as exc:
            raise RequestError from exc

        except httpx.HTTPStatusError as exc:
            exception_map = {
                401: NotAuthenticatedError,
                500: UnknownServerError,
            }
            if exc.response.status_code in exception_map:
                raise exception_map[exc.response.status_code] from exc
            raise RuntimeError from exc

        except (ValidationError, ValueError) as exc:
            raise UnknownServerError from exc

    def submit_job(
        self, token: str, workspace_id: str, resource_id: str, circuits: QuantumCircuits, *, label: str | None = None
    ) -> SubmitJobResponse:
        """Submits a quantum job to the Arnica API.

        Args:
            token (str): The authentication token to access the Arnica API.
            workspace_id (str): The unique identifier of the workspace.
            resource_id (str): The unique identifier of the resource.
            circuits (QuantumCircuits): The quantum circuits to be submitted.
            label (str | None, optional): An optional label for the job. Defaults to None

        Raises:
            RequestError: If there is a network-related error during the request.
            NotAuthenticatedError: If the provided token is invalid or expired.
            WorkspaceIDError: If the provided workspace ID is invalid.
            ResourceIDError: If the provided resource ID is invalid.
            ValueError: If the request data is invalid.
            UnknownServerError: If the Arnica API encounters an internal error or returns an invalid response.
            RuntimeError: If the Arnica API returns an unexpected HTTP status.

        Returns:
            SubmitJobResponse: Metadata about the submitted job, including its unique ID.
        """
        endpoint_url = f"{self._base_url}/v1/submit/{workspace_id}/{resource_id}"

        request_data = SubmitJobRequest(label=label, payload=circuits)

        try:
            response = self._http_client.post(
                endpoint_url,
                headers={"Authorization": f"Bearer {token}"},
                json=request_data.model_dump(mode="json"),
            )
            response.raise_for_status()
            return SubmitJobResponse.model_validate_json(response.text)

        except httpx.RequestError as exc:
            raise RequestError from exc

        except httpx.HTTPStatusError as exc:
            exception_map = {
                401: NotAuthenticatedError,
                403: WorkspaceIDError,
                404: ResourceIDError,
                422: ValueError,
                500: UnknownServerError,
            }
            if exc.response.status_code in exception_map:
                raise exception_map[exc.response.status_code] from exc
            raise RuntimeError from exc

        except ValidationError as exc:
            raise UnknownServerError from exc

    def fetch_job_state(self, token: str, job_id: UUID) -> JobState:
        """Fetches the state of a job from the Arnica API.

        Args:
            token (str): The authentication token to access the Arnica API.
            job_id (UUID): The unique identifier of the job to fetch.

        Raises:
            RequestError: If there is a network-related error during the request.
            NotAuthenticatedError: If the provided token is invalid or expired.
            JobNotFoundError: If the job with the specified ID does not exist.
            JobExpiredError: If the job has expired.
            InvalidJobIDError: If the provided job ID is not valid.
            UnknownServerError: If the Arnica API encounters an internal error or returns an invalid response.
            RuntimeError: If the Arnica API returns an unexpected HTTP status.

        Returns:
            JobState: The current state of the job.
        """
        endpoint_url = f"{self._base_url}/v1/result/{job_id}"

        try:
            response = self._http_client.get(endpoint_url, headers={"Authorization": f"Bearer {token}"})
            response.raise_for_status()
            result = ResultResponse.model_validate_json(response.text)

        except httpx.RequestError as exc:
            raise RequestError from exc

        except httpx.HTTPStatusError as exc:
            exception_map = {
                401: NotAuthenticatedError,
                403: NotAuthenticatedError,
                404: JobNotFoundError,
                410: JobExpiredError,
                422: InvalidJobIDError,
                500: UnknownServerError,
            }
            if exc.response.status_code in exception_map:
                raise exception_map[exc.response.status_code] from exc
            raise RuntimeError from exc

        except ValidationError as exc:
            raise UnknownServerError from exc

        return result.response
