import pytest
import numpy as np

from pyH2A.Utilities.Unit_Handler.quantity import Quantity


def is_list_of_strings(value):
    '''Check if a value is a non-empty list which only contains strings.

    Parameters
    ----------
    value : any
        Value to be checked.

    Returns
    -------
    bool
        True if the value is a non-empty list of strings.
    '''

    if not isinstance(value, list) or not value:
        return False

    return all(isinstance(entry, str) for entry in value)


def check_dicts(actual, expected, tolerance=1e-12, path=""):

    # Improve set assert message
    missing_in_act = set(expected.keys()) - set(actual.keys())
    missing_in_exp = set(actual.keys()) - set(expected.keys())
    assert set(actual.keys()) == set(expected.keys()), \
        f"Key mismatch at {path}\nMissing in actual: {missing_in_act}\nMissing in expected: {missing_in_exp}"
            
    for key in expected:
        current_path = f"{path}['{key}']"

        # Recursively check nested dictionaries
        if isinstance(expected[key], dict):
            check_dicts(actual[key], expected[key], tolerance, current_path)

        # Check Quantity objects
        elif isinstance(expected[key], Quantity):
            # Check that actual is also a Quantity and has the same base unit
            assert isinstance(actual[key], Quantity), f"Expected Quantity, got {type(actual[key])} at {current_path}"
            assert actual[key].base_unit == expected[key].base_unit, \
                f"Unit mismatch at {current_path}: {actual[key].base_unit} != {expected[key].base_unit}"

            # Check that base_values are close (using numpy for arrays, pytest.approx for scalars)
            if isinstance(expected[key].base_value, np.ndarray):
                np.testing.assert_allclose(
                    actual[key].base_value, 
                    expected[key].base_value, 
                    atol=tolerance, 
                    err_msg=f"Array value mismatch at {current_path}"
                )
            else:
                assert actual[key].base_value == pytest.approx(expected[key].base_value, abs=tolerance), \
                    f"Value mismatch at {current_path}: {actual[key].base_value} != {expected[key].base_value}"

        # Check that strings are identical        
        elif isinstance(expected[key], str):
            assert actual[key] == expected[key], f"String mismatch at {current_path}: {actual[key]} != {expected[key]}"

        # Check that sets (e.g. set of processed bottom keys) are identical
        elif isinstance(expected[key], set):
            assert actual[key] == expected[key], f"Set mismatch at {current_path}: {actual[key]} != {expected[key]}"

        elif isinstance(expected[key], (int, float)):
            assert actual[key] == pytest.approx(expected[key], abs=tolerance), \
                f"Numeric mismatch at {current_path}: {actual[key]} != {expected[key]}"

        # Check that lists of strings (e.g. parameter paths) are identical
        elif is_list_of_strings(expected[key]):
            assert actual[key] == expected[key], f"List mismatch at {current_path}: {actual[key]} != {expected[key]}"

        elif isinstance(expected[key], (list, tuple, np.ndarray)):
            np.testing.assert_allclose(
                actual[key], 
                expected[key], 
                atol=tolerance, 
                err_msg=f"Array/List value mismatch at {current_path}"
            )

        else:
            raise TypeError(f"Unsupported type in expected dict for key '{key}' at {current_path}: {type(expected[key])}")

