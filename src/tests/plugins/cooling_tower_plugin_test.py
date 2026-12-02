import pytest
from pyH2A.Plugins.Cooling_Tower_Plugin import Cooling_Tower_Plugin
from pyH2A.Utilities.Unit_Handler.quantity import Quantity
from pyH2A.Utilities.functional_unit import resolve_functional_unit
import numpy as np


class DummyDCF:
    """DCF object for Cooling_Tower_Plugin with configurable inputs."""

    def __init__(
        self, relative_years, ones_years, cooling_demands, max_heat_duty_per_unit, max_flowrate_per_unit,
        ventilation_power_per_unit, steel_mass_per_unit, polymer_mass_per_unit
    ):

        self.functional_unit = resolve_functional_unit('kg[H2]')
        self.inp = {
            "Time": {
                "Years": {
                    "Value": {'Operation years relative': relative_years,
                              'Operation years ones': ones_years},
                    "Unit": "-"
                },
            },
            # Wildcard rows: one row per cooling demand
            "Cooling Tower": {
                name: {
                    "Yearly_heat_duty_Value": demand["yearly_heat_duty"],
                    "Yearly_heat_duty_Unit": "kJ",
                    "Heat_duty_sizing_Value": demand["heat_duty_sizing"],
                    "Heat_duty_sizing_Unit": "W",
                    "Flowrate_sizing_Value": demand["flowrate_sizing"],
                    "Flowrate_sizing_Unit": "kg/s",
                }
                for name, demand in cooling_demands.items()
            },
            "Cooling Tower Unit": {
                "Maximum heat duty per unit": {
                    "Value": max_heat_duty_per_unit,
                    "Unit": "W"
                },
                "Maximum water flowrate per unit": {
                    "Value": max_flowrate_per_unit,
                    "Unit": "kg/s"
                },
                "Ventilation power per unit": {
                    "Value": ventilation_power_per_unit,
                    "Unit": "kW"
                },
                "Steel mass per unit": {
                    "Value": steel_mass_per_unit,
                    "Unit": "kg"
                },
                "Polymer mass per unit": {
                    "Value": polymer_mass_per_unit,
                    "Unit": "kg"
                },
            },
        }


@pytest.mark.parametrize(
    "case",
    [
        {
            "input": {
                "relative_years": np.array([0, 1]),
                "ones_years": np.array([1, 1]),
                "cooling_demands": {
                    "Electrolyzer cooling": {"yearly_heat_duty": np.array([1e9, 2e9]),
                                             "heat_duty_sizing": 3e6,
                                             "flowrate_sizing": 50.},
                    "Compressor cooling": {"yearly_heat_duty": np.array([5e8, 5e8]),
                                           "heat_duty_sizing": 1e6,
                                           "flowrate_sizing": 100.},
                },
                "max_heat_duty_per_unit": 1.5e6,
                "max_flowrate_per_unit": 40.,
                "ventilation_power_per_unit": 10.,
                "steel_mass_per_unit": 2000.,
                "polymer_mass_per_unit": 500.,
            },
            "expected": {
                "number_units": Quantity(4, '-'),
                "hourly_electricity_consumption": Quantity(np.array([40., 40.]), 'kWh'),
                "total_electricity_consumption": Quantity(700800., 'kWh'),
                "yearly_water_makeup": Quantity(np.array([664599.025254763, 1107665.0420912716]), 'kg'),
                "total_water_makeup": Quantity(1772264.0673460346, 'kg'),
                "total_steel": Quantity(8000., 'kg'),
                "total_polymer": Quantity(2000., 'kg'),
            },
        },
        {
            "input": {
                "relative_years": np.array([0, 1, 2]),
                "ones_years": np.array([1, 1, 1]),
                "cooling_demands": {
                    "Electrolyzer cooling": {"yearly_heat_duty": np.array([2e9, 3e9, 3e9]),
                                             "heat_duty_sizing": 5e6,
                                             "flowrate_sizing": 20.},
                    "Compressor cooling": {"yearly_heat_duty": np.array([1e9, 1e9, 1e9]),
                                           "heat_duty_sizing": 2e6,
                                           "flowrate_sizing": 10.},
                },
                "max_heat_duty_per_unit": 1.5e6,
                "max_flowrate_per_unit": 40.,
                "ventilation_power_per_unit": 10.,
                "steel_mass_per_unit": 2000.,
                "polymer_mass_per_unit": 500.,
            },
            "expected": {
                "number_units": Quantity(5, '-'),
                "hourly_electricity_consumption": Quantity(np.array([50., 50., 50.]), 'kWh'),
                "total_electricity_consumption": Quantity(1314000., 'kWh'),
                "yearly_water_makeup": Quantity(np.array([1329198.050509526, 1772264.0673460346, 1772264.0673460346]), 'kg'),
                "total_water_makeup": Quantity(4873726.185201595, 'kg'),
                "total_steel": Quantity(10000., 'kg'),
                "total_polymer": Quantity(2500., 'kg'),
            },
        },
    ],
    ids=[
        "Sizing limited by water flowrate",
        "Sizing limited by heat duty",
    ]
)
def test_cooling_tower_plugin(case):
    """Check Cooling_Tower_Plugin calculates number of units, electricity, water makeup and materials correctly."""

    # Unpack inputs from case
    dcf = DummyDCF(**case["input"])

    # Run plugin
    plugin = Cooling_Tower_Plugin(dcf, print_info=False)
    expected = case["expected"]
    tol = 1e-12

    assert plugin.number_units.base_value == expected["number_units"].base_value
    np.testing.assert_allclose(plugin.hourly_electricity_consumption.base_value, expected["hourly_electricity_consumption"].base_value, rtol=tol, atol=tol,)
    assert plugin.total_electricity_consumption.base_value == pytest.approx(expected["total_electricity_consumption"].base_value, rel=tol, abs=tol)
    np.testing.assert_allclose(plugin.yearly_water_makeup.base_value, expected["yearly_water_makeup"].base_value, rtol=tol, atol=tol,)
    assert plugin.total_water_makeup.base_value == pytest.approx(expected["total_water_makeup"].base_value, rel=tol, abs=tol)
    assert plugin.total_steel.base_value == pytest.approx(expected["total_steel"].base_value, rel=tol, abs=tol)
    assert plugin.total_polymer.base_value == pytest.approx(expected["total_polymer"].base_value, rel=tol, abs=tol)
