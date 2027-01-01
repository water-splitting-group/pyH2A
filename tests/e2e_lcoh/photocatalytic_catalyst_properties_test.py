from __future__ import annotations

from pathlib import Path

from pyH2A.run_pyH2A import pyH2A
from pyH2A.Utilities.Unit_Handler import Quantity
from tests.Utilities.check_dicts_for_testing import check_dicts


def test_homogeneous_catalyst_properties(tmp_path: Path) -> None:
    '''End-to-end test of the properties of a homogeneous catalyst.

    The ground truth was calculated by hand from the catalyst (0.533 g/L,
    500 g/mol, 8000 L/(cm mol), 0.5 years), the filling height (5 cm),
    2% STH, 237160.85251174067 J/mol(H2), a mean irradiation of
    0.23152718269392294 kW/m2 and a peak of 3696455.0601028306 J/m2/h.
    '''

    ground_truth = {
        'Molar catalyst concentration per volume': Quantity(0.001066, 'mol/liter'),
        'Molar catalyst Concentration per area': Quantity(0.0533, 'mol/m2'),
        'Peak TOF': Quantity(5.848509698, '1/h'),
        'Mean daily TOF': Quantity(31.65013111, '1/day'),
        'TON': Quantity(5776.148928, '-'),
        'Absorbance': Quantity(42.64, '-'),
        'Absorbed light': Quantity(1.0, '-'),
    }

    result = pyH2A('tests/end_to_end/Photocatalytic_Base_test.md', str(tmp_path))
    plugin = result.base_case.plugs['Photocatalytic_Plugin']

    check_dicts(plugin.catalyst_properties['Homogeneous'], ground_truth)


if __name__ == '__main__':
    test_homogeneous_catalyst_properties(Path('.'))
