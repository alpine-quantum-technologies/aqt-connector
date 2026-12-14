from typing import Annotated, get_args

import pytest
from pydantic import ValidationError

from aqt_connector.models import operations
from aqt_connector.models.operations import AbstractGate, GateParameter, GateR, GateRX, GateRXX, GateRZ, GateRZZ


def test_gate_types_access_warns_and_preserves_the_list() -> None:
    """Access should warn with a migration path and preserve the original shared list."""
    expected = list(get_args(operations.Gate))

    with pytest.warns(FutureWarning, match="GATE_TYPES.*2.0.*is_gate.*get_args") as warnings:
        from aqt_connector.models.operations import GATE_TYPES

        gate_types = operations.GATE_TYPES

    assert gate_types == expected
    assert GATE_TYPES is gate_types
    assert warnings[0].filename == __file__


def test_unknown_operation_attribute_raises_attribute_error() -> None:
    """Unknown attributes should raise AttributeError with the module and attribute names."""
    attribute_name = "UNKNOWN"

    with pytest.raises(AttributeError, match="aqt_connector.models.operations.*UNKNOWN"):
        getattr(operations, attribute_name)


@pytest.mark.parametrize(
    ("gate", "expected_names"),
    [
        pytest.param(GateRZ, ("phi",), id="RZ"),
        pytest.param(GateR, ("phi", "theta"), id="R"),
        pytest.param(GateRXX, ("theta",), id="RXX"),
        pytest.param(GateRX, ("theta",), id="RX"),
        pytest.param(GateRZZ, ("theta",), id="RZZ"),
    ],
)
def test_gate_exposes_only_its_rotation_parameters_in_field_order(
    gate: type[AbstractGate], expected_names: tuple[str, ...]
) -> None:
    """It should expose rotation parameters in field order without addressing or discriminator fields."""
    names = gate.parameter_names()

    assert names == expected_names


def test_parameter_names_excludes_new_unmarked_fields() -> None:
    """It should preserve inherited parameters and ignore unrelated new fields."""

    class LabelledGate(GateR):
        label: str

    names = LabelledGate.parameter_names()

    assert names == ("phi", "theta")


def test_parameter_names_includes_new_marked_fields() -> None:
    """It should discover explicitly marked parameters alongside inherited ones."""

    class ExtendedGate(GateR):
        angle: Annotated[float, GateParameter()]

    names = ExtendedGate.parameter_names()

    assert names == ("phi", "theta", "angle")


def test_parameter_names_returns_an_empty_tuple_without_marked_fields() -> None:
    """It should return no parameter names when no fields are marked."""
    names = AbstractGate.parameter_names()

    assert names == ()


def test_parameter_markers_leave_json_schema_properties_unchanged() -> None:
    """It should retain field bounds without exposing parameter markers in JSON schema."""
    properties = GateR.model_json_schema()["properties"]

    assert properties == {
        "qubit": {"minimum": 0, "title": "Qubit", "type": "integer"},
        "phi": {"minimum": 0.0, "maximum": 2.0, "title": "Phi", "type": "number"},
        "theta": {"minimum": 0.0, "maximum": 1.0, "title": "Theta", "type": "number"},
        "operation": {"const": "R", "title": "Operation", "type": "string"},
    }


def test_it_rejects_duplicate_qubits_during_model_validation() -> None:
    """It should expose duplicate qubits as a Pydantic validation error."""
    with pytest.raises(ValidationError, match="addressed qubits must be unique"):
        GateRXX(qubits=[0, 0], theta=0)


def test_duplicate_qubit_validator_raises_value_error_when_called_directly() -> None:
    """It should raise ValueError when the validator is called directly."""
    with pytest.raises(ValueError, match="addressed qubits must be unique"):
        GateRXX.validate_qubits_unique([0, 0])
