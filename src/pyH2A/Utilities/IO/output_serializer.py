'''Conversion of model data to JSON-compatible objects and back.'''

from __future__ import annotations

import math
import numbers

import numpy as np

from pyH2A.Config.constants import (
    ARRAY_FILE_KEY,
    ARRAY_KEY,
    MAXIMUM_INLINE_ARRAY_SIZE,
    NON_FINITE_KEY,
    NUMERIC_KEYS_KEY,
    QUANTITY_KEYS,
    QUANTITY_UNIT_KEY,
    QUANTITY_VALUE_KEY,
    SET_KEY,
    SINGLE_MARKER_KEYS,
)
from pyH2A.Utilities.Unit_Handler import Quantity


def serialize(entry: object,
              path: str,
              arrays: dict[str, np.ndarray]) -> object:
    '''Convert an object to a form which can be written to a JSON file.

    Parameters
    ----------
    entry : object
        Object to be converted, such as `dcf.inp`.
    path : str
        Location of the object. It names arrays in the array file and is
        shown in error messages.
    arrays : dict
        Large arrays are added to this dictionary, with their location
        as key. They have to be saved separately.

    Returns
    -------
    object
        Nested dictionaries and lists of strings, numbers, booleans and
        None.

    Raises
    ------
    TypeError
        If an object has a type which cannot be stored.
    ValueError
        If the keys of a dictionary are reserved for the file format.

    Notes
    -----
    A `Quantity` is stored in the unit it was created with, so that
    `deserialize()` restores the same value. NumPy numbers become Python
    numbers, and tuples become lists.

    Examples
    --------
    >>> serialize({'Power': {'Value': Quantity(5, 'kW')}}, 'inp', {})
    {'Power': {'Value': {'value': 5, 'unit': 'kW'}}}
    >>> serialize({'Processed': {'Value'}}, 'inp', {})
    {'Processed': {'set': ['Value']}}
    '''

    if entry is None or isinstance(entry, (str, bool, int)):
        return entry

    if isinstance(entry, float):
        return _serialize_float(float(entry))

    if isinstance(entry, np.generic):
        return serialize(entry.item(), path, arrays)

    if isinstance(entry, Quantity):
        value = serialize(entry.supplied_value, path, arrays)
        return {QUANTITY_VALUE_KEY: value, QUANTITY_UNIT_KEY: entry.supplied_unit_reference}

    if isinstance(entry, dict):
        return _serialize_dictionary(entry, path, arrays)

    if isinstance(entry, np.ndarray):
        return _serialize_array(entry, path, arrays)

    if isinstance(entry, set):
        return {SET_KEY: serialize(sorted(entry), path, arrays)}

    if isinstance(entry, (list, tuple)):
        return [
            serialize(element, f'{path} > {index}', arrays)
            for index, element in enumerate(entry)
        ]

    raise TypeError(f"'{path}' cannot be written to the output file, its type is {type(entry)}.")


def _serialize_float(number: float) -> float | dict[str, str]:
    '''Convert a number, since JSON has no infinite or missing numbers.

    Parameters
    ----------
    number : float
        Number to be converted.

    Returns
    -------
    float or dict
        The number, or its name if it is not finite.
    '''

    if math.isfinite(number):
        return number

    return {NON_FINITE_KEY: str(number)}


def _serialize_dictionary(dictionary: dict,
                          path: str,
                          arrays: dict[str, np.ndarray]) -> dict:
    '''Convert a dictionary, including one with numbers as keys.

    Parameters
    ----------
    dictionary : dict
        Dictionary whose keys are either all strings or all numbers.
    path : str
        Location of the dictionary.
    arrays : dict
        Large arrays are added to this dictionary.

    Returns
    -------
    dict
        Converted dictionary. Numbers as keys are marked, because keys
        in JSON are always strings.

    Examples
    --------
    >>> _serialize_dictionary({0.0: 'first year'}, 'inp', {})
    {'numeric_keys': {'0.0': 'first year'}}
    '''

    serialized = {
        str(key): serialize(value, f'{path} > {key}', arrays)
        for key, value in dictionary.items()
    }

    if all(isinstance(key, str) for key in dictionary):
        if _is_marked(dictionary):
            raise ValueError(
                f"'{path}' uses keys reserved for the output file: {list(dictionary)}."
            )
        return serialized

    if all(isinstance(key, numbers.Real) for key in dictionary):
        return {NUMERIC_KEYS_KEY: serialized}

    raise TypeError(f"The keys of '{path}' have to be all strings or all numbers.")


def _is_marked(dictionary: dict) -> bool:
    '''Check if a dictionary looks like a converted object.

    Parameters
    ----------
    dictionary : dict
        Dictionary to be checked.

    Returns
    -------
    bool
        Whether the keys are those which mark a converted object.
    '''

    if ARRAY_FILE_KEY in dictionary or set(dictionary) == QUANTITY_KEYS:
        return True

    return len(dictionary) == 1 and next(iter(dictionary)) in SINGLE_MARKER_KEYS


def _serialize_array(array: np.ndarray,
                     path: str,
                     arrays: dict[str, np.ndarray]) -> dict:
    '''Convert an array, moving large ones to the array file.

    Parameters
    ----------
    array : np.ndarray
        Array to be converted.
    path : str
        Location of the array.
    arrays : dict
        Large arrays are added to this dictionary.

    Returns
    -------
    dict
        Values of a small array, or location, shape and key figures of a
        large one.

    Examples
    --------
    >>> _serialize_array(np.array([1, 2]), 'inp', {})
    {'array': [1, 2]}
    >>> _serialize_array(np.ones(200), 'inp > Power', {})
    {'array_file': 'inp > Power', 'shape': [200], 'min': 1.0, 'max': 1.0, 'sum': 200.0}
    '''

    if array.size <= MAXIMUM_INLINE_ARRAY_SIZE:
        return {ARRAY_KEY: serialize(array.tolist(), path, arrays)}

    arrays[path] = array
    reference = {ARRAY_FILE_KEY: path, 'shape': list(array.shape)}

    if np.issubdtype(array.dtype, np.number):
        reference['min'] = serialize(array.min(), path, arrays)
        reference['max'] = serialize(array.max(), path, arrays)
        reference['sum'] = serialize(array.sum(), path, arrays)

    return reference


def deserialize(entry: object,
                arrays: dict[str, np.ndarray]) -> object:
    '''Restore an object which was converted by `serialize()`.

    Parameters
    ----------
    entry : object
        Content of the JSON file.
    arrays : dict
        Large arrays, with their location as key.

    Returns
    -------
    object
        Restored object, including `Quantity` objects, arrays and sets.

    Examples
    --------
    >>> deserialize({'Power': {'Value': {'value': 5, 'unit': 'kW'}}}, {})
    {'Power': {'Value': Quantity(5, 'kW')}}
    '''

    if isinstance(entry, list):
        return [deserialize(element, arrays) for element in entry]

    if not isinstance(entry, dict):
        return entry

    if _is_marked(entry):
        return _restore_marked_object(entry, arrays)

    return {key: deserialize(value, arrays) for key, value in entry.items()}


def _restore_marked_object(entry: dict,
                           arrays: dict[str, np.ndarray]) -> object:
    '''Restore an object which JSON has no type for.

    Parameters
    ----------
    entry : dict
        Converted object, see `_is_marked()`.
    arrays : dict
        Large arrays, with their location as key.

    Returns
    -------
    object
        `Quantity`, array, set, number, or dictionary with numbers as
        keys.

    Examples
    --------
    >>> _restore_marked_object({'set': ['Value']}, {})
    {'Value'}
    '''

    if ARRAY_FILE_KEY in entry:
        return arrays[entry[ARRAY_FILE_KEY]]

    if set(entry) == QUANTITY_KEYS:
        value = deserialize(entry[QUANTITY_VALUE_KEY], arrays)
        return Quantity(value, entry[QUANTITY_UNIT_KEY])

    marker, content = next(iter(entry.items()))

    if marker == NON_FINITE_KEY:
        return float(content)

    if marker == NUMERIC_KEYS_KEY:
        return {float(key): deserialize(value, arrays) for key, value in content.items()}

    if marker == SET_KEY:
        return set(deserialize(content, arrays))

    return np.array(deserialize(content, arrays))
