"""AQT-connector models for circuits."""

from collections.abc import Iterator

from pydantic import BaseModel, Field, RootModel, model_validator
from typing_extensions import Self

from aqt_connector.models.operations import Measure
from aqt_connector.models.types import Gate, Operation
from aqt_connector.models.types import OperationModel as OperationModel
from aqt_connector.models.types import is_gate as is_gate


class Circuit(RootModel[list[OperationModel]]):
    """Json encoding of a quantum circuit."""

    root: list[OperationModel] = Field(..., min_length=1, max_length=2000)

    @model_validator(mode="after")
    def ensure_measurement_at_the_end(self) -> Self:
        """Accept exactly one `Measure` instruction as last operation in the circuit."""
        operations = self.root
        validation_error = ValueError("Need exactly one `MEASURE` operation at the end of the circuit.")

        if not isinstance(operations[-1].root, Measure):
            raise validation_error

        for operation in operations[:-1]:
            if isinstance(operation.root, Measure):
                raise validation_error

        return self

    def gates(self) -> Iterator[Gate]:
        return iter(operation.root for operation in self.root if is_gate(operation.root))

    def operations(self) -> Iterator[Operation]:
        return iter(operation.root for operation in self.root)

    @property
    def number_of_qubits(self) -> int:
        """Number of qubits used by this circuit."""
        qubits: set[int] = set()
        for gate in self.gates():
            qubits = qubits.union(gate.get_qubits())

        # The circuit consists only of MEASURE and/or BARRIER operations
        if len(qubits) == 0:
            return 0
        return max(qubits) + 1


class QuantumCircuit(BaseModel):
    """A quantum circuit-type job that can run on a computing resource."""

    repetitions: int = Field(ge=1, le=2000)
    """Number of repetitions of the circuit, for statistics sampling."""

    quantum_circuit: Circuit
    """Description of the circuit to execute on the computing resource."""

    number_of_qubits: int = Field(ge=1)
    """Number of qubits used in the circuit."""

    @model_validator(mode="after")
    def validate_number_of_qubits(self) -> Self:
        quantum_circuit = self.quantum_circuit
        if self.number_of_qubits >= quantum_circuit.number_of_qubits:
            return self
        raise ValueError(f"Operations address qubits outside of given quantum register of size {self.number_of_qubits}")
