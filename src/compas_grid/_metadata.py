"""JSON values used to annotate grid entities."""

from collections.abc import Mapping
from math import isfinite
from typing import Union
from typing import cast

from typing_extensions import TypeAlias

MetadataValue: TypeAlias = Union[None, bool, int, float, str, list["MetadataValue"], dict[str, "MetadataValue"]]
Metadata: TypeAlias = dict[str, MetadataValue]


def copy_metadata(values: object) -> Metadata:
    if not isinstance(values, Mapping):
        raise TypeError("Metadata must be a mapping.")
    mapping = cast(Mapping[object, object], values)
    # COMPAS JSON treats every object with a dtype key as a serialized Data object.
    if "dtype" in mapping:
        raise ValueError("The metadata key 'dtype' is reserved by COMPAS JSON.")
    result: Metadata = {}
    try:
        for key, value in mapping.items():
            if not isinstance(key, str):
                raise TypeError("Metadata keys must be strings.")
            result[key] = _copy_value(value)
    except RecursionError as error:
        raise ValueError("Metadata must be acyclic with finite nesting.") from error
    return result


def _copy_value(value: object) -> MetadataValue:
    if isinstance(value, dict):
        return copy_metadata(cast(dict[object, object], value))
    if isinstance(value, list):
        return [_copy_value(item) for item in cast(list[object], value)]
    if isinstance(value, float) and not isfinite(value):
        raise ValueError("Metadata numbers must be finite.")
    if value is None or isinstance(value, (bool, int, float, str)):
        return value
    raise TypeError("Metadata values must be JSON values.")


def equal_values(actual: MetadataValue, expected: MetadataValue) -> bool:
    # JSON booleans are distinct from numbers, including inside arrays and objects.
    if isinstance(actual, bool) or isinstance(expected, bool):
        return actual is expected
    if isinstance(actual, list) and isinstance(expected, list):
        return len(actual) == len(expected) and all(equal_values(a, b) for a, b in zip(actual, expected))
    if isinstance(actual, dict) and isinstance(expected, dict):
        return actual.keys() == expected.keys() and all(equal_values(actual[key], value) for key, value in expected.items())
    return actual == expected
