from __future__ import annotations

from pathlib import Path

import numpy as np

from pyH2A.Analysis.Comparative_MC_Analysis import Comparative_MC_Analysis
from tests.Utilities.check_dicts_for_testing import check_dicts


def test_comparative_mc(tmp_path: Path) -> None:
    '''End-to-end test of the comparison of two Monte Carlo analyses.

    Both analyses have too few samples for smoothing, so that the smoothed
    response is the response itself.
    '''

    ground_truth_target_range = {'Target range': np.array([2.0, 3.3])}
    ground_truth_figures = {
        'Monte_Carlo_Comparative_Distance_Histogram_Test.png',
        'Monte_Carlo_Comparative_Distance_Cost_Relationship_Test.png',
        'Monte_Carlo_Combined_Plot_Test.png',
    }
    plot_arguments = {
        'directory': str(tmp_path),
        'input_file_name': 'Test',
        'save': True,
        'show': False,
        'pdf': False,
    }

    comparison = Comparative_MC_Analysis(
        'src/tests/Analysis/Comparative_MC/Comparative_MC_Test.md',
    )
    comparison.plot_comparative_distance_histogram(**plot_arguments)
    comparison.plot_comparative_distance_cost_relationship(**plot_arguments)
    comparison.plot_combined_distance(**plot_arguments)
    monte_carlo = comparison.models['Model A']['Model']
    smoothed_response = monte_carlo.distances_response_savgol[:, 1]
    response = monte_carlo.results_distances_sorted[:, -2]
    figures = {path.name for path in tmp_path.iterdir()}

    check_dicts({'Target range': comparison.target_price_range}, ground_truth_target_range)
    check_dicts({'Response': smoothed_response}, {'Response': response})
    assert figures == ground_truth_figures


if __name__ == '__main__':
    comparison = Comparative_MC_Analysis(
        'src/tests/Analysis/Comparative_MC/Comparative_MC_Test.md',
    )
    comparison.plot_combined_distance(directory = '.')
