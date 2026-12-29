from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest

from pyH2A.Analysis.Monte_Carlo_Analysis import Monte_Carlo_Analysis
from pyH2A.run_pyH2A import pyH2A
from tests.Utilities.check_dicts_for_testing import check_dicts


def get_monte_carlo_results(result):
    '''Collect the Monte Carlo results which are compared with the ground
    truth.

    Parameters
    ----------
    result : pyH2A
        Finished pyH2A run.

    Returns
    -------
    dict
        Results of the Monte Carlo analysis.
    '''

    monte_carlo = result.meta_modules['Monte_Carlo_Analysis']['Module']

    return {
        'Random seed': monte_carlo.random_seed,
        'Results': monte_carlo.results,
        'Samples in target range': len(monte_carlo.target_range_data),
        'Mean development distance': np.mean(monte_carlo.distances),
        'Shortest target distance': monte_carlo.shortest_target_distance,
        'Parameter order': monte_carlo.principal,
    }


def test_pv_e_monte_carlo(tmp_path):
    '''End-to-end test of the Monte Carlo analysis of the PV+E model with LCA.

    The first run performs the analysis, saves its results and creates all
    plots. The second run reads the saved results, with one parameter renamed
    and the order of the parameters reversed.

    The ground truth was calculated without `Monte_Carlo_Analysis`: the model
    was run directly for each sample, and the values below were derived from
    these results.
    '''

    ground_truth = {
        'Random seed': 2026,
        'Results': np.loadtxt(
            'src/tests/Analysis/Monte_Carlo/Monte_Carlo_Ground_Truth.csv',
            delimiter = ',',
        ),
        'Samples in target range': 20,
        'Mean development distance': 0.4380936032161496,
        'Shortest target distance': {
            'PV efficiency / -': 0.2467268401143485,
            'Battery energy density / kWh/kg[battery]': 0.2092438770820399,
            'Electrolyzer efficiency / kg[H2]/kWh[electricity]': 0.01922247938021984,
            'Reverse osmosis recovery rate / -': 0.4036842631986285,
            'Global warming potential (GWP100)': 1.5504846781856543,
            'Distance': 0.32460250339043367,
        },
        'Parameter order': [
            'PV efficiency / -',
            'Battery energy density / kWh/kg[battery]',
            'Electrolyzer efficiency / kg[H2]/kWh[electricity]',
            'Reverse osmosis recovery rate / -',
        ],
    }
    ground_truth_read_results = {
        **ground_truth,
        'Shortest target distance': {
            'Reverse osmosis recovery rate / -': 0.4036842631986285,
            'Electrolyzer efficiency / kg[H2]/kWh[electricity]': 0.01922247938021984,
            'Battery energy density / kWh/kg[battery]': 0.2092438770820399,
            'Solar module efficiency / -': 0.2467268401143485,
            'Global warming potential (GWP100)': 1.5504846781856543,
            'Distance': 0.32460250339043367,
        },
        'Parameter order': [
            'Reverse osmosis recovery rate / -',
            'Electrolyzer efficiency / kg[H2]/kWh[electricity]',
            'Battery energy density / kWh/kg[battery]',
            'Solar module efficiency / -',
        ],
    }
    ground_truth_figures = {
        'Monte_Carlo_Colored_Scatter_PV_E_Monte_Carlo_Test.png',
        'Monte_Carlo_Colored_Scatter_3D_PV_E_Monte_Carlo_Test.png',
        'Monte_Carlo_Distance_Histogram_PV_E_Monte_Carlo_Test.png',
        'Monte_Carlo_Distance_Response_Relationship_PV_E_Monte_Carlo_Test.png',
    }

    ground_truth_shown_values = {
        'PV efficiency / -': ['20%', '30%'],
        'Battery energy density / kWh/kg[battery]': ['0.144', '0.25'],
        'Electrolyzer efficiency / kg[H2]/kWh[electricity]': ['0.0185', '0.022'],
        'Reverse osmosis recovery rate / -': ['40%', '80%'],
    }

    result = pyH2A(
        'src/tests/Analysis/Monte_Carlo/PV_E_Monte_Carlo_Test.md',
        str(tmp_path),
    )
    result_read = pyH2A(
        'src/tests/Analysis/Monte_Carlo/PV_E_Monte_Carlo_Read_Results_Test.md',
        str(tmp_path),
    )
    parameter_table = result.meta_modules['Monte_Carlo_Analysis']['Module'].parameter_table
    shown_values = {
        name: [base, limit]
        for name, base, _, limit in parameter_table['Table Data'][1:]
    }
    figures = {path.name for path in tmp_path.iterdir()}

    check_dicts(get_monte_carlo_results(result), ground_truth)
    check_dicts(get_monte_carlo_results(result_read), ground_truth_read_results)
    check_dicts(shown_values, ground_truth_shown_values)
    assert figures == ground_truth_figures


@pytest.mark.parametrize(
    'changed_entries, message',
    [
        ({'dependent_variable': 'Levelized cost / EUR/kg[H2]'}, 'Dependent variable'),
        ({'paths': ['Battery > Energy density > Value']}, 'is not stored'),
        ({'types': ['factor']}, 'is not stored'),
        ({'value_ranges': [[0.2, 0.4]]}, 'is not stored'),
        ({'optimization_direction': 'minimize'}, 'optimization at every point'),
        (
            {
                'paths': ['Photovoltaic > Efficiency > Value', 'Battery > Energy density > Value'],
                'types': ['value', 'value'],
                'value_ranges': [[0.2, 0.3], [0.1, 0.2]],
            },
            'has to use each',
        ),
    ],
    ids = [
        'dependent_variable',
        'path',
        'type',
        'value_range',
        'optimization',
        'unused_column',
    ],
)
def test_read_results_mismatch(changed_entries,
                               message,
                               tmp_path):
    '''Results of a different analysis are rejected.'''

    matching_entries = {
        'results': np.array([[0.25, 3.0]]),
        'random_seed': 2026,
        'dependent_variable': 'Levelized cost / USD/kg[H2]',
        'paths': ['Photovoltaic > Efficiency > Value'],
        'types': ['value'],
        'value_ranges': [[0.2, 0.3]],
    }
    results_file = tmp_path / 'results.npz'
    np.savez(results_file, **{**matching_entries, **changed_entries})

    monte_carlo = Monte_Carlo_Analysis(None, run = False)
    monte_carlo.dependent_variable = {'Label': 'Levelized cost / USD/kg[H2]'}
    monte_carlo.parameters = {
        'PV efficiency': {
            'Parameter': ['Photovoltaic', 'Efficiency', 'Value'],
            'Type': 'value',
            'Values': np.array([0.2, 0.3]),
        },
    }

    with pytest.raises(ValueError, match = message):
        monte_carlo.read_results(results_file)


def test_no_samples_in_target_range():
    '''An error is raised if no sample is within the target range.'''

    monte_carlo = Monte_Carlo_Analysis(None, run = False)
    monte_carlo.results = np.array([[0.25, 3.0]])
    monte_carlo.target_range = np.array([1.0, 2.0])
    monte_carlo.dependent_variable = {'Name': 'Levelized cost', 'Unit': 'USD/kg[H2]'}

    with pytest.raises(ValueError, match = 'Levelized cost > Target range'):
        monte_carlo.target_range_components()


def write_changed_input(tmp_path: Path,
                        original_text: str,
                        changed_text: str) -> str:
    '''Write the Monte Carlo input file with one changed entry.

    Parameters
    ----------
    tmp_path : Path
        Folder in which the file is written.
    original_text : str
        Text which is replaced.
    changed_text : str
        New text.

    Returns
    -------
    str
        Path to the changed input file.
    '''

    original_file = Path('src/tests/Analysis/Monte_Carlo/PV_E_Monte_Carlo_Test.md')
    changed_file = tmp_path / 'input.md'
    changed_file.write_text(original_file.read_text().replace(original_text, changed_text))

    return str(changed_file)


@pytest.mark.parametrize(
    'changed_entry, error, message',
    [
        ('factor | 0.75; 1.5', AssertionError, 'Reference value'),
        ('Factor | 1; 1.5', ValueError, 'Type'),
    ],
    ids = ['reference_not_in_range', 'unknown_type'],
)
def test_invalid_parameter(changed_entry: str,
                           error: type[Exception],
                           message: str,
                           tmp_path: Path,
                           monkeypatch: pytest.MonkeyPatch) -> None:
    '''Invalid parameters are rejected before the simulation starts.'''

    input_file = write_changed_input(tmp_path, 'value | Base; 30%', changed_entry)

    # The simulation fails with a TypeError if it is started.
    monkeypatch.setattr(Monte_Carlo_Analysis, 'perform_full_monte_carlo', None)

    with pytest.raises(error, match = message):
        Monte_Carlo_Analysis(input_file)


def test_negative_target_range(monkeypatch: pytest.MonkeyPatch) -> None:
    '''The target region is drawn for negative values, e.g. avoided emissions.'''

    parameter = {'Reference': 0.0, 'Limit': 1.0, 'Values': np.array([0.0, 1.0])}
    grid_axis = np.array([0.0, 1.0])
    target_region = {
        'Grid Values': np.meshgrid(grid_axis, grid_axis),
        'Dependent Variable 2D': np.array([[0.0, -1.0], [-1.0, -3.0]]),
    }

    monte_carlo = Monte_Carlo_Analysis(None, run = False)
    monte_carlo.dependent_variable = {'Unit': 'kg[CO2]/kg[H2]'}
    monte_carlo.target_range = np.array([-2.0, -1.5])
    monte_carlo.target_range_data = np.array([[0.5, 0.5, 0.5, -1.8]])
    monte_carlo.principal = ['A', 'B', 'C']
    monte_carlo.base_case = [0.0, 0.0, 0.0]
    monte_carlo.parameters = {
        name: {**parameter, 'Index': index}
        for index, name in enumerate(monte_carlo.principal)
    }
    monkeypatch.setattr(monte_carlo, 'target_range_2D_region', lambda grid_points: target_region)

    figure = monte_carlo.plot_colored_scatter(directory = '.', show = False)
    filled_region = figure.axes[0].collections[0].get_paths()[0]

    assert filled_region.contains_point((0.95, 0.95))
    assert not filled_region.contains_point((0.05, 0.05))


def test_few_samples_are_not_smoothed() -> None:
    '''The response is not smoothed if there are too few samples for it.'''

    ground_truth = {'Response': np.array([[0.25, 3.0], [0.75, 2.0]])}

    monte_carlo = Monte_Carlo_Analysis(None, run = False)
    monte_carlo.parameters = {'A': {'Reference': 0.0, 'Limit': 1.0, 'Index': 0}}
    monte_carlo.principal = ['A']
    monte_carlo.results = np.array([[0.75, 2.0], [0.25, 3.0]])

    monte_carlo.full_distance_response_relationship()

    check_dicts({'Response': monte_carlo.distances_response_savgol}, ground_truth)


if __name__ == '__main__':
    pyH2A(
        'src/tests/Analysis/Monte_Carlo/PV_E_Monte_Carlo_Test.md',
        '.',
    )
