import numpy as np

from pyH2A.run_pyH2A import pyH2A
from pyH2A.Utilities.input_modification import convert_input_to_dictionary
from tests.Utilities.check_dicts_for_testing import check_dicts


def test_pv_e_sensitivity(tmp_path):
    '''End-to-end test of the sensitivity analysis of the PV+E model with LCA.

    The ground truth was calculated without `Sensitivity_Analysis`: the
    model was run directly for each parameter value.
    '''

    ground_truth = {
        'PV efficiency / -': {
            'Values': np.array([0.18, 0.3]),
            'Dependent variable': np.array([2.1852947474148956, 1.6074069359139886]),
        },
        'Battery energy density / kWh/kg[battery]': {
            'Values': np.array([0.75, 1.5]),
            'Dependent variable': np.array([2.237060941666846, 1.8445846474124916]),
        },
        'Electrolyzer efficiency / kg[H2]/kWh[electricity]': {
            'Values': np.array([0.01, 0.022]),
            'Dependent variable': np.array([3.77490103416619, 1.7162626962138499]),
        },
        'Reverse osmosis recovery rate / -': {
            'Values': np.array([0.2, 0.8]),
            'Dependent variable': np.array([2.0408227945396686, 2.0408227945396686]),
        },
    }
    ground_truth_base_case = {
        'Global warming potential (GWP100)': {
            'Value': 2.0408227945396686,
            'Unit': 'kg[$CO_{2}$-Eq]/kg[H2]',
        },
    }
    ground_truth_saved_battery = {
        'Parameter path': 'Battery > Energy density > Value',
        'Type': 'factor',
        'Base value': 1.0,
        'Lower value': 0.75,
        'Upper value': 1.5,
        'Dependent variable (lower value)': 2.237060941666846,
        'Dependent variable (upper value)': 1.8445846474124916,
    }

    result = pyH2A(
        'src/tests/Analysis/Sensitivity_Analysis/PV_E_Sensitivity_Test.md',
        str(tmp_path),
    )
    sensitivity = result.meta_modules['Sensitivity_Analysis']['Module']
    saved_results = convert_input_to_dictionary(
        'src/tests/Analysis/Sensitivity_Analysis/Sensitivity_Output.txt',
    )
    figures = [path.name for path in tmp_path.iterdir()]

    check_dicts(sensitivity.results, ground_truth)
    check_dicts(saved_results['Base case'], ground_truth_base_case)
    check_dicts(
        saved_results['Sensitivity']['Battery energy density / kWh/kg[battery]'],
        ground_truth_saved_battery,
    )
    assert figures == ['Sensitivity_Box_Plot_PV_E_Sensitivity_Test.png']


if __name__ == '__main__':
    # pyH2A(
    #     'src/tests/Analysis/Sensitivity_Analysis/PV_E_Sensitivity_Test.md',
    #     '.',
    # )
    pyH2A(
        'src/tests/Analysis/Sensitivity_Analysis/PV_E_Cost_Sensitivity_Test.md',
        '.',
    )
