from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest

from pyH2A.Analysis.Development_Distance_Time_Analysis import Development_Distance_Time_Analysis
from pyH2A.run_pyH2A import pyH2A
from tests.Utilities.check_dicts_for_testing import check_dicts

INPUT_FILE = (
    'tests/Analysis/Development_Distance_Time/PV_E_Development_Distance_Time_Test.md'
)


def test_development_distance_time(tmp_path: Path) -> None:
    '''End-to-end test with the historical data of PV and electrolyzers.

    The ground truth was calculated without the analysis module, using
    `numpy.polyfit` and `scipy.optimize.curve_fit`. The published results
    are those of the plots in `data/PV_E/Historical_Data` of the
    original repository (github.com/jschneidewind/pyH2A). The mean
    development distance is not reproduced exactly, since the model is not
    identical to the published one.
    '''

    ground_truth = {
        'Datapoints': 51,
        'First distance': -0.8774697074345827,
        'Mean distance': -0.38644508075322487,
        'Linear coefficients': np.array([-0.05409917427886765, 1.986839838436344]),
    }
    ground_truth_asymptotic = {
        'Asymptotic coefficients': np.array([2.0308286666925577, 0.035565372546209166]),
    }
    published_year_ticks = {
        'Linear model': np.array([2020, 2025, 2030, 2035]),
        'Asymptotic model': np.array([2020, 2030, 2040, 2050, 2060]),
    }
    published_distances = {
        'Mean development distance in target range': 0.54,
        'Linear model in 2060': 2.1,
        'Asymptotic model in 2060': 0.73,
    }
    ground_truth_figures = {
        'Distance_Time_Histogram_PV_E_Development_Distance_Time_Test.png',
        'Distance_Response_Time_Relationship_PV_E_Development_Distance_Time_Test.png',
        'Distance_Time_Relationship_PV_E_Development_Distance_Time_Test.png',
    }

    result = pyH2A(INPUT_FILE, str(tmp_path))
    analysis = result.meta_modules['Development_Distance_Time_Analysis']['Module']

    values = {
        'Datapoints': len(analysis.distances),
        'First distance': analysis.distances[0],
        'Mean distance': np.mean(analysis.distances),
        'Linear coefficients': analysis.linear_coefficients,
    }
    asymptotic_values = {'Asymptotic coefficients': analysis.asymptotic_coefficients}
    year_ticks = {
        'Linear model': analysis.determine_year_ticks(analysis.linear_distance_model)[0],
        'Asymptotic model': analysis.determine_year_ticks(analysis.asymptotic_distance_model)[0],
    }
    distances = {
        'Mean development distance in target range': np.mean(analysis.monte_carlo.distances),
        'Linear model in 2060': analysis.linear_distance_model[-1],
        'Asymptotic model in 2060': analysis.asymptotic_distance_model[-1],
    }
    figures = {path.name for path in tmp_path.iterdir()}

    check_dicts(values, ground_truth)
    # The coefficients of the iterative fits agree within their tolerance.
    check_dicts(asymptotic_values, ground_truth_asymptotic, tolerance = 1e-6)
    check_dicts(year_ticks, published_year_ticks)
    check_dicts(distances, published_distances, tolerance = 0.01)
    assert figures == ground_truth_figures


def test_unknown_parameter(tmp_path: Path) -> None:
    '''A column which is not a parameter of the Monte Carlo analysis is rejected.'''

    historical_data = tmp_path / 'Historical_Data.csv'
    historical_data.write_text('# Year\tUnknown parameter\n2010\t1.0\n2020\t2.0\n')
    analysis = Development_Distance_Time_Analysis(INPUT_FILE)

    with pytest.raises(KeyError, match = 'Unknown parameter'):
        analysis.import_historical_data(str(historical_data))


if __name__ == '__main__':
    pyH2A(INPUT_FILE, '.')
