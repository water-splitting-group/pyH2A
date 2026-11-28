from pyH2A.Utilities.IO import input_resolver_function
from pyH2A.Utilities.Unit_Handler.quantity import Quantity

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

if __name__ == "__main__":
    test_input_resolver()
    test_processed_bottom_keys()