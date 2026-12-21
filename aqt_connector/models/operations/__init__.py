"""AQT-connector models for quantum operations."""

import warnings
from typing import Final, get_args

from ._common import AbstractGate as AbstractGate
from ._common import AbstractOperation as AbstractOperation
from ._common import Bit as Bit
from ._common import GateParameter as GateParameter
from ._common import GateRZ as GateRZ
from ._common import Measure as Measure
from ._common import SingleQubitGate as SingleQubitGate
from ._ibex import GateR as GateR
from ._ibex import GateRXX as GateRXX
from ._lynx import Barrier as Barrier
from ._lynx import GateRX as GateRX
from ._lynx import GateRZZ as GateRZZ
from ._types import Gate as Gate
from ._types import GateInstructionName as GateInstructionName
from ._types import Operation as Operation
from ._types import OperationModel as OperationModel
from ._types import OperationName as OperationName
from ._types import RegisterInstructionName as RegisterInstructionName
from ._types import is_gate as is_gate

__all__ = [
    "Bit",
    "AbstractOperation",
    "AbstractGate",
    "GateParameter",
    "SingleQubitGate",
    "GateRZ",
    "Measure",
    "GateR",
    "GateRXX",
    "Barrier",
    "GateRX",
    "GateRZZ",
    "GATE_TYPES",
    "Gate",
    "GateInstructionName",
    "Operation",
    "OperationModel",
    "OperationName",
    "RegisterInstructionName",
    "is_gate",
]

_GATE_TYPES: Final[list[type[Gate]]] = list(get_args(Gate))


def __getattr__(name: str) -> list[type[Gate]]:
    """Provide deprecated access to GATE_TYPES until version 2.0."""
    if name == "GATE_TYPES":
        warnings.warn(
            "GATE_TYPES is deprecated and will be removed in version 2.0; "
            "use is_gate() to identify gates or list(typing.get_args(Gate)) to enumerate gate classes.",
            FutureWarning,
            stacklevel=2,
        )
        return _GATE_TYPES
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
