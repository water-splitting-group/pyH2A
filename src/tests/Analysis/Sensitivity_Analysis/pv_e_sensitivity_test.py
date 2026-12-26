import numpy as np

from pyH2A.run_pyH2A import pyH2A
from pyH2A.Utilities.input_modification import convert_input_to_dictionary
from tests.Utilities.check_dicts_for_testing import check_dicts


def get_shown_values(figure):
    '''Read the parameter values shown in the sensitivity box plot.

    Parameters
    ----------
    figure : matplotlib.figure.Figure
        Sensitivity box plot.

    Returns
    -------
    list of str
        Values shown for each parameter, from bottom to top.
    '''

    labels = figure.axes[0].get_yticklabels()

    # The first line of each label contains the name of the parameter.
    return [label.get_text().split('\n')[1] for label in labels]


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
    ground_truth_shown_values = [
        '20%, 40%, 80%',
        '30%, 20%, 18%',
        '1.5x, 1x, 0.75x',
        '0.022, 0.0185, 0.01',
    ]

    result = pyH2A(
        'src/tests/Analysis/Sensitivity_Analysis/PV_E_Sensitivity_Test.md',
        str(tmp_path),
    )
    sensitivity = result.meta_modules['Sensitivity_Analysis']['Module']
    figure = result.meta_modules['Sensitivity_Analysis']['Sensitivity box plot']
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
    assert get_shown_values(figure) == ground_truth_shown_values
    assert figures == ['Sensitivity_Box_Plot_PV_E_Sensitivity_Test.png']


def test_pv_e_cost_sensitivity(tmp_path):
    '''End-to-end test of the sensitivity analysis of the levelized cost.

    The ground truth was calculated without `Sensitivity_Analysis`: the
    model was run directly for each parameter value.
    '''

    ground_truth = {
        'Stack repl. cost (% of E-CAPEX)': {
            'Values': np.array([0.2, 0.8]),
            'Dependent variable': np.array([3.144222958983068, 3.467309352602267]),
        },
        'PV CAPEX (USD/kW)': {
            'Values': np.array([400, 1600]),
            'Dependent variable': np.array([2.274594131695127, 5.080309802013808]),
        },
        'Electrolyzer CAPEX (USD/kW)': {
            'Values': np.array([400, 1600]),
            'Dependent variable': np.array([2.657504035530993, 4.515048998005393]),
        },
        'Electrolyzer efficiency (kg H_{2}/kWh)': {
            'Values': np.array([0.015, 0.025]),
            'Dependent variable': np.array([4.007614046199023, 2.4098575868264414]),
        },
        'PV power loss per year': {
            'Values': np.array([0.0025, 0.01]),
            'Dependent variable': np.array([3.2227696225263847, 3.319104693722943]),
        },
        'Electrolyzer power increase per year': {
            'Values': np.array([0.0015, 0.006]),
            'Dependent variable': np.array([3.231678944526838, 3.29434732389531]),
        },
    }
    ground_truth_base_case = {
        'Levelized cost': {'Value': 3.2519184235228007, 'Unit': 'USD/kg[H2]'},
    }
    ground_truth_shown_values = [
        '0.15%, 0.3%, 0.6%',
        '0.25%, 0.5%, 1%',
        '20%, 40%, 80%',
        '0.025, 0.0185, 0.015',
        '400, 784, 1600',
        '400, 818, 1600',
    ]

    result = pyH2A(
        'src/tests/Analysis/Sensitivity_Analysis/PV_E_Cost_Sensitivity_Test.md',
        str(tmp_path),
    )
    sensitivity = result.meta_modules['Sensitivity_Analysis']['Module']
    figure = result.meta_modules['Sensitivity_Analysis']['Sensitivity box plot']
    saved_results = convert_input_to_dictionary(
        'src/tests/Analysis/Sensitivity_Analysis/Cost_Sensitivity_Output.txt',
    )
    figures = [path.name for path in tmp_path.iterdir()]

    check_dicts(sensitivity.results, ground_truth)
    check_dicts(saved_results['Base case'], ground_truth_base_case)
    assert get_shown_values(figure) == ground_truth_shown_values
    assert figures == ['Sensitivity_Box_Plot_PV_E_Cost_Sensitivity_Test.png']


if __name__ == '__main__':
    # pyH2A(
    #     'src/tests/Analysis/Sensitivity_Analysis/PV_E_Sensitivity_Test.md',
    #     '.',
    # )
    pyH2A(
        'src/tests/Analysis/Sensitivity_Analysis/PV_E_Cost_Sensitivity_Test.md',
        '.',
    )
    pyH2A(
        'src/tests/Analysis/Sensitivity_Analysis/PV_E_Cost_Sensitivity_Test.md',
        '.',
    )
