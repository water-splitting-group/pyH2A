import numpy as np
import pytest

from pyH2A.Analysis.Monte_Carlo_Analysis import Monte_Carlo_Analysis
from pyH2A.run_pyH2A import pyH2A
from pyH2A.Utilities.input_modification import convert_input_to_dictionary
from tests.Utilities.check_dicts_for_testing import check_dicts


def test_pv_e_monte_carlo_optimization(tmp_path):
    '''End-to-end test of a Monte Carlo analysis with an optimization at
    every point.

    The ground truth was calculated without the analysis modules: for each
    sample, the model was run directly on a grid of PV powers and battery
    capacities, which was refined around the lowest result (PV power in
    steps of 0.5 MW). The optimization of sample 5 reaches the maximum
    number of iterations, so that this sample is not part of the results.
    '''

    # Columns: PV efficiency, battery energy density, electrolyzer
    # efficiency, optimal PV power, optimal battery capacity, GWP100
    ground_truth = np.array([
        [
            0.21789348136754363, 0.21319518908462398, 0.02006933190890036,
            768.5, 300.0, 1.3148803557557471,
        ],
        [
            0.2639913165715154, 0.17562009333969034, 0.019685843586598164,
            781.5, 300.0, 1.1734718950191645,
        ],
        [
            0.2467268401143485, 0.24649799321721338, 0.019472647254250557,
            772.5, 300.0, 1.216108892521767,
        ],
        [
            0.23705005271080481, 0.2415041170169515, 0.01929216569895191,
            770.5, 300.0, 1.2685145180229855,
        ],
        [
            0.2790518245853265, 0.2237896022903832, 0.02000819221239551,
            780.5, 300.0, 1.0838301736924332,
        ],
        [
            0.29051438366771737, 0.19860629181016928, 0.020821132171654082,
            784.5, 300.0, 1.0208364088878092,
        ],
        [
            0.21773531918230488, 0.23154489738781042, 0.01854494168828382,
            767.5, 300.0, 1.4158528068213307,
        ],
    ])
    ground_truth_file = {
        'optimization_direction': 'minimize',
        'optimized_names': ['Photovoltaic nominal power / MW', 'Battery design capacity / MWh'],
        'optimized_paths': [
            'Photovoltaic > Nominal power > Value',
            'Battery > Design capacity > Value',
        ],
        'optimized_value_ranges': [[500, 3000], [300, 4000]],
    }

    ground_truth_unsuccessful_samples = {
        'Sample 5': {
            'PV efficiency / -': 0.23549173343096513,
            'Battery energy density / kWh/kg[battery]': 0.21140230523933304,
            'Electrolyzer efficiency / kg[H2]/kWh[electricity]': 0.020340358951708368,
        },
    }

    result = pyH2A(
        'src/tests/Analysis/Monte_Carlo/PV_E_Monte_Carlo_Optimization_Test.md',
        str(tmp_path),
    )
    monte_carlo = result.meta_modules['Monte_Carlo_Analysis']['Module']
    results = monte_carlo.results
    figures = [path.name for path in tmp_path.iterdir()]

    # The result hardly depends on the PV power around the optimum. Rounding
    # differences between CPUs therefore shift the optimal power by several
    # MW, and the optimal result by a few 1e-5.
    check_dicts({'Varied': results[:, :3]}, {'Varied': ground_truth[:, :3]})
    check_dicts({'Optimized': results[:, 3:5]}, {'Optimized': ground_truth[:, 3:5]}, tolerance = 10)
    check_dicts({'GWP100': results[:, 5]}, {'GWP100': ground_truth[:, 5]}, tolerance = 1e-4)
    assert len(monte_carlo.target_range_data) == 3
    assert figures == ['Monte_Carlo_Colored_Scatter_PV_E_Monte_Carlo_Optimization_Test.png']

    results_file = 'src/tests/Analysis/Monte_Carlo/Monte_Carlo_Optimization_Output.npz'

    with np.load(results_file) as data:
        saved_optimization = {key: data[key].tolist() for key in ground_truth_file}

    check_dicts(saved_optimization, ground_truth_file)

    monte_carlo.read_results(results_file)
    check_dicts({'Results': monte_carlo.results}, {'Results': results})

    report = convert_input_to_dictionary(
        'src/tests/Analysis/Monte_Carlo/Monte_Carlo_Optimization_Output_Optimization.txt',
    )
    check_dicts(
        report['Samples without successful optimization'],
        ground_truth_unsuccessful_samples,
    )


def test_optimization_report(tmp_path,
                             capsys):
    '''Unsuccessful optimizations are excluded, reported and cause a warning.'''

    ground_truth_report = {
        'Samples': {'Value': 3},
        'Successful optimizations': {'Value': 2},
        'Unsuccessful optimizations': {'Value': 1},
        'Mean model evaluations per sample': {'Value': 130},
        'Minimum model evaluations per sample': {'Value': 100},
        'Maximum model evaluations per sample': {'Value': 170},
        'Total model evaluations': {'Value': 390},
    }

    monte_carlo = Monte_Carlo_Analysis(None, run = False)
    monte_carlo.input_file = 'input.md'
    monte_carlo.parameters = {'PV efficiency': {'Index': 0}}
    monte_carlo.values = np.array([[0.2], [0.25], [0.3]])

    # Columns: varied parameter, optimized parameter, number of model
    # evaluations, dependent variable
    results = monte_carlo.exclude_unsuccessful_optimizations(np.array([
        [0.2, 760, 100, 1.3],
        [0.25, 770, 170, np.nan],
        [0.3, 780, 120, 1.1],
    ]))
    monte_carlo.save_optimization_report(tmp_path / 'report.txt')
    report = convert_input_to_dictionary(str(tmp_path / 'report.txt'))

    check_dicts({'Results': results}, {'Results': [[0.2, 760, 1.3], [0.3, 780, 1.1]]})
    check_dicts(report['Optimization at every point'], ground_truth_report)
    check_dicts(
        report['Samples without successful optimization'],
        {'Sample 2': {'PV efficiency': 0.25}},
    )
    assert 'sample 2 did not complete successfully' in capsys.readouterr().out


def test_parameter_varied_and_optimized():
    '''A parameter cannot be varied and optimized at the same time.'''

    inp = {
        'Dependent variable': {
            'Levelized cost': {
                'Path to variable': 'Dependent Variables > Levelized cost > Value',
                'Variable unit': 'USD/kg[H2]',
            },
        },
        'Optimization_Analysis': {'Direction': {'Value': 'minimize'}},
        'Parameters - Optimization_Analysis': {
            'PV power': {
                'Parameter path': 'Photovoltaic > Nominal power > Value',
                'Values': '500; 3000',
            },
        },
        'Photovoltaic': {'Nominal power': {'Value': 1000, 'Unit': 'MW'}},
    }

    monte_carlo = Monte_Carlo_Analysis(None, run = False)
    monte_carlo.parameters = {
        'PV power': {'Parameter': ['Photovoltaic', 'Nominal power', 'Value']},
    }

    with pytest.raises(ValueError, match = 'is also varied'):
        monte_carlo.read_optimization(inp)


if __name__ == '__main__':
    pyH2A(
        'src/tests/Analysis/Monte_Carlo/PV_E_Monte_Carlo_Optimization_Test.md',
        '.',
    )
