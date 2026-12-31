import numpy as np
import pytest

from pyH2A.Utilities.IO import input_resolver_function
from pyH2A.Utilities.IO.input_processing import is_numerical, process_input, report_unused_inputs
from pyH2A.Utilities.input_modification import Inp_Wrapper
from pyH2A.Utilities.Unit_Handler.quantity import Quantity

from tests.Utilities.check_dicts_for_testing import check_dicts


@pytest.mark.parametrize('path', ['{Factor > Row > Valeu, -}',
                                  '{Factor > Row > Value, -} * {Factor > Other row > Value, -}'])
def test_invalid_multiplier_path_raises(path):
    '''An invalid path in a path column raises an error instead of the multiplier being skipped.'''

    dictionary = {'Factor': {'Row': {'Value': 3, 'Unit': '-'}},
                  'Target': {'Row': {'Value': 10, 'Unit': '-', 'Path': path}}}

    with pytest.raises(KeyError):
        process_input(dictionary, 'Target', 'Row', 'Value')

def test_multiplier_column_follows_naming_convention():
    '''The multiplier of "Usage_Value" is only taken from "Usage_Path" (not from the "Path" column of "Value"),
    no matter if the value is read via a path or processed directly. Rows without unit column also get their multiplier.'''

    dictionary = {'Factor': {'Row': {'Value': 10, 'Unit': '-'}},
                  'Target': {'Row': {'Value': 5, 'Unit': '-', 'Path': '{Factor > Row > Value, -}',
                                     'Usage_Value': 7, 'Usage_Unit': '-'}},
                  'Reader': {'Row': {'Value': '{Target > Row > Usage_Value, -}', 'Unit': '-'}},
                  'No unit': {'Row': {'Value': 2, 'Path': 3}}}

    assert process_input(dictionary, 'Reader', 'Row', 'Value') == 7
    assert process_input(dictionary, 'Target', 'Row', 'Usage_Value').unit['-'] == 7
    assert process_input(dictionary, 'Target', 'Row', 'Value') == 50
    assert process_input(dictionary, 'No unit', 'Row', 'Value') == 6

def test_array_at_path_location_is_not_modified():
    '''Multiplying a value read via a path does not modify the array of the Quantity at the path location.'''

    dictionary = {'Target': {'Row': {'Value': np.array([1., 2.]), 'Unit': 'kW'}},
                  'Reader': {'Row': {'Value': '{Target > Row > Value, kW}', 'Path': 3, 'Unit': 'kW'}}}

    np.testing.assert_array_equal(process_input(dictionary, 'Reader', 'Row', 'Value'), [3., 6.])
    np.testing.assert_array_equal(dictionary['Target']['Row']['Value'].unit['kW'], [1., 2.])

@pytest.mark.parametrize('cell, expected', [('{Target > Row > Value, kW*h} * 2', 4.), # "*" in unit of path
                                            ('{Target > Row > Value, kW*h}*{Target > Row > Value, kW*h}', 4.),
                                            ('2 * 3', 6),
                                            ('A * B', 'A * B'), # text is kept as is
                                            ('2 *', '2 *'),])
def test_multiple_entry_strings(cell, expected):
    '''Only strings whose entries (separated by "*" outside of braces) are all numbers or paths are multiplied.'''

    dictionary = {'Target': {'Row': {'Value': 2, 'Unit': 'kW*h'}},
                  'Reader': {'Row': {'Value': cell}}}

    assert process_input(dictionary, 'Reader', 'Row', 'Value') == expected

@pytest.mark.parametrize('value', [np.int64(3), np.float32(3)])
def test_numpy_scalars(value):
    '''numpy scalars are processed (incl. multiplier) and resolved like Python numbers.'''

    dcf = Inp_Wrapper({'Target': {'Row': {'Value': value, 'Path': 2, 'Unit': 'kg'}}})
    input_dict = {'Target': {'Row': {'Value': {'type': {float, int}}, 'Unit': {'dimension': 'mass'}}}}

    resolved = input_resolver_function(input_dict, dcf, 'TestPlugin')

    check_dicts(resolved, {'Target': {'Row': {'Value': Quantity(6, 'kg')}}})

def test_bool_is_not_numerical():
    '''Booleans are not treated as numbers (e.g. multiplied with the multiplier of their path column).'''

    dictionary = {'Target': {'Row': {'Value': True, 'Path': 3, 'Unit': '-'}}}

    with pytest.raises(ValueError):
        process_input(dictionary, 'Target', 'Row', 'Value')


def test_unused_columns(capsys: pytest.CaptureFixture[str]) -> None:
    '''Only columns with the exact name or suffix of a unit or path are exempted.'''

    ground_truth = {
        'Cost Path': True,
        'Unit cost': True,
        'Former': True,
        'Unit': False,
        'Cost_Unit': False,
        'Path': False,
        'Cost_Path': False,
        'Comment': False,
        'Full Name': False,
        'Former Value': False,
    }
    row = {column: 2 for column in ground_truth}
    row['Value'] = 5
    row['Cost_Value'] = 3
    row['Processed'] = {'Value', 'Cost_Value'}

    report_unused_inputs({'Table': {'Row': row}}, 'Table')
    output = capsys.readouterr().out
    is_reported = {column: f'"Table > Row > {column}"' in output for column in ground_truth}

    check_dicts(is_reported, ground_truth)


@pytest.mark.parametrize(
    ('value', 'expected'),
    [
        (2, True),
        (0.5, True),
        (np.int64(2), True),
        (np.float32(0.5), True),
        (np.array([1, 2]), True),
        (True, False),
        (np.bool_(True), False),
        (1j, False),
        ('2', False),
        (None, False),
        ({'Value': 2}, False),
        (Quantity(2, 'kg'), False),
    ],
    ids = lambda value: type(value).__name__,
)
def test_is_numerical(value: object,
                      expected: bool) -> None:
    '''Real numbers, NumPy scalars and arrays are numerical, booleans are not.'''

    assert is_numerical(value) is expected
