import copy

import numpy as np

from pyH2A.Utilities.Analysis_Utilities.analysis_utilities import process_parameters
from pyH2A.Utilities.input_modification import set_by_path
from pyH2A.Utilities.IO.input_processing import process_cell


def get_whole_inp():
    return {'Formula': {'Row': {'Value': '{Target > Row > Value, -} * 2', 'Unit': '-'}},
            'Target': {'Row': {'Value': 3, 'Path': 2, 'Unit': '-'}}}

def test_process_parameters_base_values():
    '''Base values of formula cells are resolved, without modifying the input dictionary
    (which would affect base values of other parameters and all runs using it).'''

    whole_inp = get_whole_inp()
    parameters_inp = {'Formula parameter': {'Parameter path': 'Formula > Row > Value', 'Values': 'Base; 20'},
                      'Target parameter': {'Parameter path': 'Target > Row > Value', 'Values': 'Base; 20'}}

    parameters = process_parameters(parameters_inp, whole_inp)

    np.testing.assert_array_equal(parameters['Formula parameter']['Values'], [12, 20])
    assert parameters['Formula parameter']['Reference'] == 12
    assert parameters['Formula parameter']['Limit'] == 20

    np.testing.assert_array_equal(parameters['Target parameter']['Values'], [3, 20])
    assert parameters['Target parameter']['Reference'] == 3
    assert parameters['Target parameter']['Limit'] == 20

    assert whole_inp == get_whole_inp()

def test_set_by_path_factor_for_formula():
    '''A factor applied to a formula cell is appended as an additional entry of the formula.'''

    whole_inp = get_whole_inp()

    set_by_path(whole_inp, ['Formula', 'Row', 'Value'], 1.5, value_type = 'factor')

    assert whole_inp['Formula']['Row']['Value'] == '{Target > Row > Value, -} * 2 * 1.5'
    assert process_cell(copy.deepcopy(whole_inp), 'Formula', 'Row', 'Value') == 18
