"""ARNICA API response bodies for resources."""

from datetime import datetime

from pydantic import Field

from aqt_connector.models import BaseModelSerialisable
from aqt_connector.models.arnica.resources import ResourceStatus, ResourceType
from aqt_connector.models.resources import (
    Capabilities,
    Characterisation,
    GateInstruction,
    GateParameter,
    RegisterInstruction,
    TwoQubitGateFidelity,
)


class ResourceDetails(BaseModelSerialisable):
    """Model for the response of the ARNICA resource details endpoint."""

    id: str
    name: str
    type: ResourceType
    status: ResourceStatus
    available_qubits: int
    status_updated_at: datetime
    characterisation: Characterisation | None = None
    capabilities: Capabilities = Capabilities(
        instructions=[
            GateInstruction(
                name="R",
                qubit_count=1,
                parameters=[
                    GateParameter(name="phi", unit="pi", minimum=0.0, maximum=2.0),
                    GateParameter(name="theta", unit="pi", minimum=0.0, maximum=1.0),
                ],
            ),
            GateInstruction(
                name="RZ",
                qubit_count=1,
                parameters=[
                    GateParameter(name="phi", unit="pi", minimum=None, maximum=None),
                ],
            ),
            GateInstruction(
                name="RXX",
                qubit_count=2,
                parameters=[
                    GateParameter(name="theta", unit="pi", minimum=0.0, maximum=0.5),
                ],
            ),
            RegisterInstruction(name="MEASURE", qubit_count="all", parameters=()),
        ],
        max_qubits=20,
    )


class WorkspaceResource(BaseModelSerialisable):
    """Model of a resource within a workspace."""

    id: str
    name: str
    type: ResourceType


class CharacterisationResponse(BaseModelSerialisable, Characterisation):
    """Model for the characterisation of a resource."""

    two_qubit_gate_fidelity: list[TwoQubitGateFidelity] = Field(default_factory=list)
