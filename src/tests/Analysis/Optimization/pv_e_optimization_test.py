from pyH2A.Analysis.Optimization_Analysis import Optimization_Analysis
from pyH2A.run_pyH2A import pyH2A
from pyH2A.Utilities.input_modification import convert_input_to_dictionary
from tests.Utilities.check_dicts_for_testing import check_dicts


def test_pv_e_optimization(tmp_path):
    '''End-to-end test of the optimization of the PV+E model with LCA.

    The ground truth was calculated without `Optimization_Analysis`: the
    model was run directly on a grid of parameter values, which was
    refined around the lowest result (PV power in steps of 0.5 MW).
    '''

    ground_truth_parameters = {
        'Electrolyzer nominal power / MW': 1000.0,
        'Photovoltaic nominal power / MW': 1360.5,
        'Battery design capacity / MWh': 300.0,
    }
    ground_truth_results = {
        'Optimal result': 1.5150736569185477,
        'Base case result': 2.0408227945396686,
    }

    result = pyH2A(
        'src/tests/Analysis/Optimization/PV_E_Optimization_Test.md',
        str(tmp_path),
    )
    results = result.meta_modules['Optimization_Analysis']['Module'].results
    saved_tables = convert_input_to_dictionary(
        'src/tests/Analysis/Optimization/Optimization_Output.txt',
    )
    saved_parameters = {
        name: row['Optimal value']
        for name, row in saved_tables['Optimal parameters'].items()
    }

    # The result hardly depends on the PV power around the optimum, so that
    # the power is less precise than the result.
    check_dicts(results['Optimal parameters'], ground_truth_parameters, tolerance = 2)
    check_dicts(
        {key: results[key] for key in ground_truth_results},
        ground_truth_results,
        tolerance = 1e-5,
    )
    check_dicts(saved_parameters, results['Optimal parameters'])
    check_dicts(
        {key: saved_tables['Optimization'][key]['Value'] for key in ground_truth_results},
        ground_truth_results,
        tolerance = 1e-5,
    )


def test_maximize():
    '''The dependent variable is maximized for a single parameter.

    The model was run directly on a grid of PV powers, which showed that
    the result is highest at the upper bound.
    '''

    inp = convert_input_to_dictionary('src/tests/Analysis/Optimization/PV_E_Optimization_Test.md')
    inp['Optimization_Analysis']['Direction']['Value'] = 'maximize'
    del inp['Parameters - Optimization_Analysis']['Electrolyzer nominal power / MW']
    del inp['Parameters - Optimization_Analysis']['Battery design capacity / MWh']

    optimization = Optimization_Analysis(None, run = False)
    optimization.read_input(inp)
    optimal_values, optimal_result, _ = optimization.optimize(inp)

    check_dicts(
        {'PV power': optimal_values[0], 'Result': optimal_result},
        {'PV power': 3000.0, 'Result': 3.9157018114434665},
        tolerance = 1e-4,
    )


if __name__ == '__main__':
    # pyH2A(
    #     'src/tests/Analysis/Optimization/PV_E_Optimization_Test.md',
    #     '.',
    # )
    pyH2A(
        'src/tests/Analysis/Optimization/PV_E_Cost_Optimization_Test.md',
        '.',
    )
