from typing import Literal, TypeAlias, TypeGuard

from pydantic import Field, RootModel

from ._common import AbstractGate, GateRZ, Measure
from ._ibex import GateR, GateRXX
from ._lynx import Barrier, GateRX, GateRZZ

Gate: TypeAlias = GateRZ | GateR | GateRXX | GateRX | GateRZZ
Operation: TypeAlias = Gate | Measure | Barrier

RegisterInstructionName: TypeAlias = Literal["MEASURE", "BARRIER"]
GateInstructionName: TypeAlias = Literal["RXX", "R", "RZ", "RZZ", "RX"]
OperationName: TypeAlias = RegisterInstructionName | GateInstructionName


class OperationModel(RootModel[Operation]):
    """Model for the items in a Circuit.

    This extra wrapper is introduced to leverage the pydantic
    tagged-union parser.
    """

    root: Operation = Field(..., discriminator="operation")


def is_gate(operation: Operation) -> TypeGuard[Gate]:
    """Whether an operation is a quantum gate."""
    return isinstance(operation, AbstractGate)
