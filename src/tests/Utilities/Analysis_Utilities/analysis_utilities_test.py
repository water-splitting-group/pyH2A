import copy
from pathlib import Path

import numpy as np
import pytest

from pyH2A.Analysis.Monte_Carlo_Analysis import Monte_Carlo_Analysis
from pyH2A.Analysis.Optimization_Analysis import Optimization_Analysis
from pyH2A.Analysis.Sensitivity_Analysis import Sensitivity_Analysis
from pyH2A.Utilities.Analysis_Utilities.analysis_utilities import (
    process_parameters,
    read_dependent_variable,
)
from pyH2A.Utilities.input_modification import convert_input_to_dictionary, set_by_path
from pyH2A.Utilities.IO.input_processing import process_cell
from tests.Utilities.check_dicts_for_testing import check_dicts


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


def test_process_parameters_factor():
    '''The reference of a factor parameter is a factor of 1.'''

    ground_truth = {
        'PV efficiency': {
            'Parameter': ['Photovoltaic', 'Efficiency', 'Value'],
            'Type': 'factor',
            'Values': np.array([1.0, 1.5]),
            'Reference': 1.0,
            'Limit': 1.5,
            'Percent': False,
            'Index': 0,
            'Input Index': 0,
        },
    }

    parameters = process_parameters(
        {
            'PV efficiency': {
                'Parameter path': 'Photovoltaic > Efficiency > Value',
                'Type': 'factor',
                'Values': '1.5; 1',
            },
        },
        {'Photovoltaic': {'Efficiency': {'Value': 0.2}}},
        keys = ['Parameter path', 'Values', 'Type'],
    )

    check_dicts(parameters, ground_truth)


def test_process_parameters_factor_with_base():
    '''`Base` is rejected for factors, since it is a value and not a factor.'''

    parameters_inp = {
        'PV efficiency': {
            'Parameter path': 'Photovoltaic > Efficiency > Value',
            'Type': 'factor',
            'Values': 'Base; 1.5',
        },
    }
    whole_inp = {'Photovoltaic': {'Efficiency': {'Value': 0.2}}}

    with pytest.raises(ValueError, match = 'Base'):
        process_parameters(parameters_inp, whole_inp)


@pytest.mark.parametrize('values', ['Base', 'Base; 0.2', '0.1; Base; 0.3'])
def test_process_parameters_invalid_values(values: str) -> None:
    '''A value range has to consist of two different values.'''

    parameters_inp = {
        'PV efficiency': {
            'Parameter path': 'Photovoltaic > Efficiency > Value',
            'Values': values,
        },
    }
    whole_inp = {'Photovoltaic': {'Efficiency': {'Value': 0.2}}}

    with pytest.raises(ValueError, match = 'PV efficiency'):
        process_parameters(parameters_inp, whole_inp)


def test_process_parameters_percentage_equal_to_base_value() -> None:
    '''A percentage is the base value despite rounding errors (12.3% is not exactly 0.123).'''

    ground_truth = {'Values': np.array([0.123, 0.2]), 'Reference': 0.123, 'Limit': 0.2}
    parameters_inp = {
        'PV efficiency': {
            'Parameter path': 'Photovoltaic > Efficiency > Value',
            'Values': '12.3%; 20%',
        },
    }
    whole_inp = {'Photovoltaic': {'Efficiency': {'Value': 0.123}}}

    parameter = process_parameters(parameters_inp, whole_inp)['PV efficiency']

    assert ground_truth['Reference'] in parameter['Values']
    check_dicts({key: parameter[key] for key in ground_truth}, ground_truth)


def test_process_parameters_listed_twice() -> None:
    '''The same parameter cannot be listed twice under different names.'''

    parameters_inp = {
        'Efficiency': {'Parameter path': 'PV > Efficiency > Value', 'Values': 'Base; 0.3'},
        'PV efficiency': {'Parameter path': 'PV>Efficiency>Value', 'Values': 'Base; 0.4'},
    }
    whole_inp = {'PV': {'Efficiency': {'Value': 0.2}}}

    with pytest.raises(ValueError, match = "'Efficiency' and 'PV efficiency' are the same"):
        process_parameters(parameters_inp, whole_inp)


@pytest.mark.parametrize('module_name', ['Monte_Carlo', 'Sensitivity', 'Optimization'])
def test_parameter_name_listed_twice(module_name: str,
                                     tmp_path: Path) -> None:
    '''A second row with the same name is rejected instead of replacing the first one.'''

    input_file = tmp_path / 'input.md'
    input_file.write_text(
        f'# Parameters - {module_name}_Analysis\n\n'
        'Name | Parameter path | Values\n'
        '--- | --- | ---\n'
        'Efficiency | PV > Efficiency > Value | Base; 0.3\n'
        'Efficiency | PV > Efficiency > Value | Base; 0.4\n'
    )

    with pytest.raises(ValueError, match = "'Efficiency' is listed twice"):
        convert_input_to_dictionary(str(input_file))


def test_read_dependent_variable_invalid_target_range() -> None:
    '''A target range has to consist of two values.'''

    dependent_variable = {
        'Levelized cost': {
            'Path to variable': 'Dependent Variables > Levelized cost > Value',
            'Variable unit': 'USD/kg[H2]',
            'Target range': '2.0',
        },
    }
    keys = ['Path to variable', 'Variable unit', 'Target range']

    with pytest.raises(ValueError, match = 'Target range'):
        read_dependent_variable(dependent_variable, keys = keys)


@pytest.mark.parametrize(
    'module, input_file',
    [
        (Monte_Carlo_Analysis, 'Monte_Carlo/PV_E_Monte_Carlo_Test.md'),
        (Optimization_Analysis, 'Optimization/PV_E_Cost_Optimization_Test.md'),
        (Sensitivity_Analysis, 'Sensitivity_Analysis/PV_E_Cost_Sensitivity_Test.md'),
    ],
    ids = ['monte_carlo', 'optimization', 'sensitivity'],
)
def test_missing_output_folder(module: type,
                               input_file: str,
                               tmp_path: Path) -> None:
    '''A missing output folder is reported before the model is evaluated.'''

    original_text = Path('src/tests/Analysis', input_file).read_text()
    changed_file = tmp_path / 'input.md'
    changed_file.write_text(
        original_text.replace('Output File | src/tests/', 'Output File | missing_folder/')
    )

    with pytest.raises(FileNotFoundError, match = 'Output File > Value'):
        module(str(changed_file))
