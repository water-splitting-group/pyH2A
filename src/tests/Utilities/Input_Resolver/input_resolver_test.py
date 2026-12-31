import pytest

from pyH2A.Utilities.IO import input_resolver_function
from pyH2A.Utilities.Unit_Handler.quantity import Quantity
from pyH2A.Utilities.input_modification import Inp_Wrapper

from tests.Utilities.Input_Resolver.input_resolver_test_data import DummyDCF, input_dict, input_dict_resolved
from tests.Utilities.check_dicts_for_testing import check_dicts


def test_input_resolver():

    dummy_dcf = DummyDCF()

    actual = input_resolver_function(input_dict, dummy_dcf, 'TestPlugin')   

    check_dicts(actual, input_dict_resolved)

def test_processed_bottom_keys():
    '''Bottom keys in the "Processed" set are not processed again, while the other bottom keys
    of the same row are. Resolved bottom keys are added to the "Processed" set.'''

    dummy_dcf = DummyDCF()
    dummy_dcf.inp['Utilities']['Water']['Processed'] = {'Usage_Value'}

    actual = input_resolver_function(input_dict, dummy_dcf, 'TestPlugin')

    expected_water = {
        'Usage_Value': Quantity(2, 'J/kg'),  # Usage_Path is not applied, since Usage_Value is already processed
        'Cost_Value': Quantity(625.0, 'USD/J'),  # Cost_Path is applied, since Cost_Value is not yet processed
        'Type': 'water'
    }

    check_dicts(actual['Utilities']['Water'], expected_water)
    assert dummy_dcf.inp['Utilities']['Water']['Processed'] == {'Usage_Value', 'Cost_Value', 'Type'}

def test_no_double_processing():
    '''A bottom key which is read via a path before it is resolved itself is only processed once
    (its path multiplier is only applied once) and is stored as a Quantity.'''

    dcf = Inp_Wrapper({
        'Factor': {'Row': {'Value': 2, 'Unit': '-'}},
        'Target': {'Row': {'Value': 10, 'Unit': '-', 'Path': '{Factor > Row > Value, -}'}},
        'Reader': {'Row': {'Value': '{Target > Row > Value, -}', 'Unit': '-'}},
    })
    row_dict = {'Value': {'type': {float, int}}, 'Unit': {'dimension': 'dimensionless'}}

    # "Reader" is resolved first (processing "Target" by reading it via a path), "Target" afterwards
    reader = input_resolver_function({'Reader': {'Row': row_dict}}, dcf, 'Plugin_1')
    check_dicts(dcf.inp['Target']['Row'], {'Value': Quantity(20, '-'), 'Unit': '-', 'Path': '{Factor > Row > Value, -}',
                                           'Former Value': 10, 'Processed': {'Value'}})  # stored as Quantity
    target = input_resolver_function({'Target': {'Row': row_dict}}, dcf, 'Plugin_2')

    check_dicts(reader, {'Reader': {'Row': {'Value': Quantity(20, '-')}}})
    check_dicts(target, {'Target': {'Row': {'Value': Quantity(20, '-')}}})

def test_optional_and_unknown_columns(capsys: pytest.CaptureFixture[str]) -> None:
    '''Missing and empty optional columns are left out, and unknown entries are reported.'''

    ground_truth = {
        'Complete': {'Value': 'a', 'Image': 'b'},
        'Empty': {'Value': 'a'},
        'Misspelled': {'Value': 'a'},
    }
    ground_truth_output = 'Warning: "Table > Misspelled > Images" has not been processed\n'

    row_dict = {'Value': {'type': {str}}, 'Image': {'type': {str}, 'optional': True}}
    dcf = Inp_Wrapper({
        'Table': {
            'Complete': {'Value': 'a', 'Image': 'b', 'Comment': 'c'},
            'Empty': {'Value': 'a', 'Image': '', 'Images': ''},
            'Misspelled': {'Value': 'a', 'Images': 'b'},
        },
    })

    resolved = input_resolver_function({'Table': {'<...>': row_dict}}, dcf, 'Analysis')

    check_dicts(resolved['Table'], ground_truth)
    assert capsys.readouterr().out == ground_truth_output

if __name__ == "__main__":
    test_input_resolver()
    test_processed_bottom_keys()
    test_no_double_processing()