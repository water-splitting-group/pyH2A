from pathlib import Path

import pytest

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

    # The result hardly depends on the PV power around the optimum. Rounding
    # differences between CPUs therefore shift the optimal power by several
    # MW, and the optimal result by a few 1e-5.
    check_dicts(results['Optimal parameters'], ground_truth_parameters, tolerance = 10)
    check_dicts(
        {key: results[key] for key in ground_truth_results},
        ground_truth_results,
        tolerance = 1e-4,
    )
    check_dicts(saved_parameters, results['Optimal parameters'])
    check_dicts(
        {key: saved_tables['Optimization'][key]['Value'] for key in ground_truth_results},
        ground_truth_results,
        tolerance = 1e-4,
    )


def test_pv_e_cost_optimization(tmp_path):
    '''End-to-end test of the optimization of the levelized cost.

    The ground truth was calculated without `Optimization_Analysis`: the
    model was run directly for PV to electrolyzer ratios between the
    bounds, in steps of 0.00025 around the lowest result. The optimum is
    slightly below the ratio of the base case (1.5, based on Chang 2020).
    '''

    parameter_name = 'Photovoltaic nominal power ratio to electrolyzer / -'
    ground_truth_results = {
        'Optimal result': 3.5668110450772206,
        'Base case result': 3.5668313921031967,
    }

    result = pyH2A(
        'src/tests/Analysis/Optimization/PV_E_Cost_Optimization_Test.md',
        str(tmp_path),
    )
    results = result.meta_modules['Optimization_Analysis']['Module'].results
    saved_tables = convert_input_to_dictionary(
        'src/tests/Analysis/Optimization/Cost_Optimization_Output.txt',
    )
    saved_value = saved_tables['Optimal parameters'][parameter_name]['Optimal value']

    # The result hardly depends on the ratio around the optimum, so that
    # the ratio is less precise than the result.
    check_dicts(results['Optimal parameters'], {parameter_name: 1.49725}, tolerance = 0.005)
    check_dicts(
        {key: results[key] for key in ground_truth_results},
        ground_truth_results,
        tolerance = 1e-5,
    )
    check_dicts({parameter_name: saved_value}, results['Optimal parameters'])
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


def test_warnings(tmp_path: Path,
                  capsys: pytest.CaptureFixture[str]) -> None:
    '''A stopped optimization is reported, and unused inputs only once.'''

    unused_warning = 'Warning: "Unused table > Entry > Value" has not been processed'
    path_warning = 'Warning: "Utilities > Process Water > Path" is not used'
    optimization_warning = 'Warning: The optimization did not complete successfully'
    ground_truth = {unused_warning: 1, path_warning: 1, optimization_warning: 1}

    original_text = Path(
        'src/tests/Analysis/Optimization/PV_E_Cost_Optimization_Test.md',
    ).read_text()
    changed_text = original_text.replace(
        'Output File | src/tests/Analysis/Optimization/Cost_Optimization_Output.txt',
        'Maximum iterations | 1',
    )
    input_file = tmp_path / 'input.md'
    input_file.write_text(f'''{changed_text}

# Unused table

Name | Value | Unit
--- | --- | ---
Entry | 2 | -

# Utilities

Name | Path
--- | ---
Process Water | 2
''')

    pyH2A(str(input_file), str(tmp_path))
    output = capsys.readouterr().out

    check_dicts({warning: output.count(warning) for warning in ground_truth}, ground_truth)


if __name__ == '__main__':
    pyH2A(
        'src/tests/Analysis/Optimization/PV_E_Optimization_Test.md',
        '.',
    )
    pyH2A(
        'src/tests/Analysis/Optimization/PV_E_Cost_Optimization_Test.md',
        '.',
    )
