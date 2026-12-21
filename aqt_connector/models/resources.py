"""AQT-connector models for resources."""

from datetime import datetime
from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, Field, PositiveInt, model_validator
from typing_extensions import Self

from aqt_connector.models.operations import GateInstructionName, RegisterInstructionName


class GateFidelity(BaseModel):
    """**Gate fidelity**

    Specifies the gate fidelity with a value between 0 and 100 and an additional
    uncertainty value. The sum of these two values cannot exceed 100.
    """  # noqa: D415

    value: float = Field(ge=0, le=100)
    uncertainty: float = Field(ge=0, le=100)

    @model_validator(mode="after")
    def check_passwords_match(self) -> Self:
        if self.value + self.uncertainty > 100:
            raise ValueError("Value plus uncertainty > 100%")
        return self


def keys_are_contiguous(fidelity_dict: dict[str, GateFidelity]) -> dict[str, GateFidelity]:
    for i, key in enumerate(fidelity_dict.keys()):
        if key != str(i):
            raise ValueError("Keys are not contiguous!")
    return fidelity_dict


class PositiveFloatValueWithUncertainty(BaseModel):
    value: float = Field(gt=0)
    uncertainty: float = Field(ge=0)


class Characterisation(BaseModel):
    """Characterisation data describing a resources properties.

    Details can be found in the description of `Characterisation` in https://arnica.aqt.eu/api/v1/docs

    Attributes:
        single_qubit_gate_fidelity: The single-qubit gate fidelity for each qubit.
        mean_two_qubit_gate_fidelity: The mean two-qubit gate fidelity.
        spam_fidelity_lower_bound: The SPAM fidelity (lower bound).
        t2_coherence_time_s: T2 coherence time (no Spin Echo) in seconds.
        t1_s: T1 in seconds. Literature value from https://doi.org/10.1103/PhysRevA.62.032503.
        readout_time_micros: The duration of detecting the ion state in microseconds.
        single_qubit_gate_duration_micros: Average duration to execute a single-qubit gate in microseconds.
        two_qubit_gate_duration_micros: Average duration to execute a two-qubit gate in microseconds.
        updated_at: Timestamp when this was last updated.
    """

    single_qubit_gate_fidelity: Annotated[dict[str, GateFidelity], AfterValidator(keys_are_contiguous)]
    mean_two_qubit_gate_fidelity: GateFidelity
    spam_fidelity_lower_bound: float = Field(..., ge=0, le=100)
    t2_coherence_time_s: PositiveFloatValueWithUncertainty
    t1_s: PositiveFloatValueWithUncertainty
    readout_time_micros: float = Field(ge=0)
    single_qubit_gate_duration_micros: float = Field(ge=0)
    two_qubit_gate_duration_micros: float = Field(ge=0)
    updated_at: datetime


def indices_are_non_negative_and_ordered(qubits: tuple[int, int]) -> tuple[int, int]:
    """Ensure that the qubit indices are non-negative and in ascending order."""
    if any(index < 0 for index in qubits):
        raise ValueError("Qubit indices cannot be negative!")
    if qubits[0] == qubits[1]:
        raise ValueError("Qubit indices are equal!")
    if qubits[0] > qubits[1]:
        raise ValueError("Qubit indices are not ordered!")
    return qubits


class TwoQubitGateFidelity(GateFidelity):
    """Two-qubit gate fidelity for a specific pair of qubits.

    Attributes:
        qubits: The pair of qubits for which this fidelity applies. By convention, the lower-indexed
            qubit comes first.
        value: The fidelity value for this pair of qubits, between 0 and 100.
        uncertainty: The uncertainty associated with the fidelity value, between 0 and 100.
    """

    qubits: Annotated[
        tuple[int, int], Field(min_length=2, max_length=2), AfterValidator(indices_are_non_negative_and_ordered)
    ]


class GateParameter(BaseModel):
    """Parameter accepted by a gate instruction.

    Attributes:
        name: The parameter name.
        unit: The parameter unit.
        minimum (optional): The lower bound, or None if unbounded.
        maximum (optional): The upper bound, or None if unbounded.
    """

    name: str
    unit: Literal["pi"]
    minimum: float | None = None
    maximum: float | None = None


class RegisterInstruction(BaseModel):
    """Instruction acting on the entire qubit register.

    Attributes:
        name: The instruction name.
        qubit_count: The instruction acts on all qubits.
        parameters: An empty tuple, as register instructions take no parameters.
    """

    name: RegisterInstructionName
    qubit_count: Literal["all"]
    parameters: tuple[()]


class GateInstruction(BaseModel):
    """Quantum gate supported by a resource.

    Attributes:
        name: The gate name.
        qubit_count: The number of qubits the gate acts on.
        parameters: The parameters accepted by the gate.
    """

    name: GateInstructionName
    qubit_count: PositiveInt
    parameters: list[GateParameter]


class Capabilities(BaseModel):
    """Instructions supported by a resource.

    Attributes:
        instructions: The supported gates and register instructions.
        max_qubits: The maximum number of qubits that can be addressed in a quantum circuit submitted to this resource.
    """

    instructions: list[GateInstruction | RegisterInstruction]
    max_qubits: PositiveInt
