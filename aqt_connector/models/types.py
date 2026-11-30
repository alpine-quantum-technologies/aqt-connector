from typing import TypeAlias, TypeGuard

from pydantic import Field, RootModel

from aqt_connector.models.operations import AbstractGate, Barrier, GateR, GateRX, GateRXX, GateRZ, GateRZZ, Measure

Gate: TypeAlias = GateRZ | GateR | GateRXX | GateRX | GateRZZ
Operation: TypeAlias = Gate | Measure | Barrier


class OperationModel(RootModel[Operation]):
    """Model for the items in a Circuit.

    This extra wrapper is introduced to leverage the pydantic
    tagged-union parser.
    """

    root: Operation = Field(..., discriminator="operation")


def is_gate(operation: Operation) -> TypeGuard[Gate]:
    """Whether an operation is a quantum gate."""
    return isinstance(operation, AbstractGate)
