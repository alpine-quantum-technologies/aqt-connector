# Changelog

## Unreleased

* Add support for Python 3.15.

## aqt-connector 1.2.0
* Add operation name types #71
* Add `Circuit.operations()` to iterate over all operations in a circuit #72

## aqt-connector 1.1.0
* Add models for resource capability #69
* Deprecate `aqt_connector.models.operations.GATE_TYPES` for removal in version 2.0. Use `is_gate()` to identify gates or `list(typing.get_args(Gate))` to enumerate gate classes.

## aqt-connector 0.7.0
* Access tokens are now refreshed if they expire during job result polling #59
* Added fetch resource details #54
* Fixed an issue in the Arnica adapter that threw a RuntimeError instead of a JobExpiredError when a job has been expired #60

## aqt-connector 0.6.0
* Remove the upper limit on the number of circuit qubits #57

## aqt-connector 0.5.0
* Add new characterisation response model #47

## aqt-connector 0.4.0
* Function to (blockingly) await for the final result of a job #13
* Description regarding access tokens storage and expiration in README #14
* The caller of the wait_for_final_state function can stay updated about the job state during polling #19
* Add context manager to close http clients #23
* Improve validation logic for measurement operations in circuits #29
* Remove support for Python 3.9, add support for Python 3.14. Update dependencies #32

## aqt-connector 0.3.0
* Increase circuit qubit limit to <=31 #11

## aqt-connector 0.2.0
* Add fetch job state #8
* Add Arnica API schemas and update the models #4

## aqt-connector 0.1.0
* Add license and changelog. Update pyproject.toml #3
* Move py.typed to correct location in package directory #1 
* Initial version
