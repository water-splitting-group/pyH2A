import pytest
from pyH2A.Plugins.Water_Treatment_Plugin import Water_Treatment_Plugin
from pyH2A.Utilities.Unit_Handler.quantity import Quantity
from pyH2A.Utilities.functional_unit import resolve_functional_unit
import numpy as np


class DummyDCF:
    """DCF object for Water_Treatment_Plugin with configurable inputs."""

    def __init__(
        self, yearly_water_mass, inhibitors_per_water_mass, biocide_per_water_mass
    ):

        self.functional_unit = resolve_functional_unit('kg[H2]')
        self.inp = {
            "Water Treatment": {
                "Yearly water mass to treat": {
                    "Value": yearly_water_mass,
                    "Unit": "kg"
                },
                "Corrosion and scale inhibitors per water mass": {
                    "Value": inhibitors_per_water_mass,
                    "Unit": "kg/kg"
                },
                "Biocide per water mass": {
                    "Value": biocide_per_water_mass,
                    "Unit": "kg/kg"
                },
            },
        }


@pytest.mark.parametrize(
    "case",
    [
        {
            "input": {
                "yearly_water_mass": np.array([1e6, 2e6, 1.5e6]),
                "inhibitors_per_water_mass": 1e-4,
                "biocide_per_water_mass": 2e-5,
            },
            "expected": {
                "yearly_inhibitors": Quantity(np.array([100., 200., 150.]), 'kg'),
                "total_inhibitors": Quantity(450., 'kg'),
                "yearly_biocide": Quantity(np.array([20., 40., 30.]), 'kg'),
                "total_biocide": Quantity(90., 'kg'),
            },
        },
    ],
    ids=[
        "Realistic case - Cooling water circuit"
    ]
)
def test_water_treatment_plugin(case):
    """Check Water_Treatment_Plugin calculates inhibitor and biocide masses correctly."""

    # Unpack inputs from case
    dcf = DummyDCF(**case["input"])

    # Run plugin
    plugin = Water_Treatment_Plugin(dcf, print_info=False)
    expected = case["expected"]
    tol = 1e-12

    np.testing.assert_allclose(plugin.yearly_inhibitors.base_value, expected["yearly_inhibitors"].base_value, rtol=tol, atol=tol,)
    assert plugin.total_inhibitors.base_value == pytest.approx(expected["total_inhibitors"].base_value, rel=tol, abs=tol)
    np.testing.assert_allclose(plugin.yearly_biocide.base_value, expected["yearly_biocide"].base_value, rtol=tol, atol=tol,)
    assert plugin.total_biocide.base_value == pytest.approx(expected["total_biocide"].base_value, rel=tol, abs=tol)
