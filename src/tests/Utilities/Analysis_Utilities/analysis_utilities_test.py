import copy

import numpy as np
import pytest

from pyH2A.Utilities.Analysis_Utilities.analysis_utilities import (read_dependent_variable,
                                                                   process_parameters)
from pyH2A.Utilities.input_modification import set_by_path
from pyH2A.Utilities.IO.input_processing import process_cell

INPUT = {'Photovoltaic': {'Efficiency': {'Value': 0.2}}}

def test_read_dependent_variable():
    dependent_variable = read_dependent_variable(
        {'Levelized cost': {'Path to variable': 'Dependent Variables > Levelized cost > Value',
                            'Variable unit': 'USD/kg[H2]',
                            'Target range': '3; 2.5'}},
        keys = ['Path to variable', 'Variable unit', 'Target range'])

    assert dependent_variable['Name'] == 'Levelized cost'
    assert dependent_variable['Path'] == ['Dependent Variables', 'Levelized cost', 'Value']
    assert dependent_variable['Unit'] == 'USD/kg[H2]'
    assert dependent_variable['Label'] == 'Levelized cost / USD/kg[H2]'
    np.testing.assert_array_equal(dependent_variable['Target range'], [3., 2.5])

@pytest.mark.parametrize(
    "parameter, expected",
    [
        # 'Base' is replaced by the base value, which is the reference
        ({'Type': 'value', 'Values': 'Base; 30%'}, {'Values': [0.2, 0.3], 'Reference': 0.2, 'Limit': 0.3}),
        ({'Type': 'value', 'Values': '0.1; Reference'}, {'Values': [0.1, 0.2], 'Reference': 0.2, 'Limit': 0.1}),
        # Factors are multiplied with the base value, so the reference is a factor of 1
        ({'Type': 'factor', 'Values': '1.5; 1'}, {'Values': [1., 1.5], 'Reference': 1., 'Limit': 1.5}),
    ],
)
def test_process_parameters(parameter, expected):
    parameters_inp = {'PV efficiency': {'Parameter path': 'Photovoltaic > Efficiency > Value', **parameter}}

    processed = process_parameters(parameters_inp, INPUT, keys = ['Parameter path', 'Values', 'Type'])['PV efficiency']

    assert processed['Parameter'] == ['Photovoltaic', 'Efficiency', 'Value']
    assert processed['Type'] == parameter['Type']
    np.testing.assert_array_equal(processed['Values'], expected['Values'])
    assert processed['Reference'] == expected['Reference']
    assert processed['Limit'] == expected['Limit']
    assert processed['Index'] == processed['Input Index'] == 0

def test_process_parameters_factor_without_base():
    '''The base value of a factor parameter is a factor of 1, `Base` cannot be used.'''

    parameters_inp = {'PV efficiency': {'Parameter path': 'Photovoltaic > Efficiency > Value',
                                        'Type': 'factor', 'Values': 'Base; 1.5'}}

    with pytest.raises(ValueError, match = 'Base'):
        process_parameters(parameters_inp, INPUT, keys = ['Parameter path', 'Values', 'Type'])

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
