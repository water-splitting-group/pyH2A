import pytest
from pyH2A.Plugins.Pump_Plugin import Pump_Plugin
from pyH2A.Utilities.Unit_Handler.quantity import Quantity
from pyH2A.Utilities.functional_unit import resolve_functional_unit
import numpy as np


class DummyDCF:
    """DCF object for Pump_Plugin with configurable inputs."""

    def __init__(
        self, suffix, relative_years, ones_years, capacity_factor, hourly_liquid_masses,
        efficiency, nominal_pressure_drop, minimum_flowrate_ratio, nominal_flowrate_per_unit,
        steel_mass_per_unit, pump_independent_from_year, main_stream_independent_from_year
    ):

        pump_table = "Pump" if suffix is None else f"Pump {suffix}"
        hourly_mass_table = "Pump Hourly Liquid Mass" if suffix is None else f"Pump Hourly Liquid Mass {suffix}"

        self.functional_unit = resolve_functional_unit('kg[H2]')
        self.inp = {
            "Time": {
                "Years": {
                    "Value": {'Operation years relative': relative_years,
                              'Operation years ones': ones_years},
                    "Unit": "-"
                },
            },
            "Technical Operating Parameters and Specifications": {
                "Operating capacity factor": {
                    "Value": capacity_factor,
                    "Unit": "-"
                },
            },
            hourly_mass_table: {
                name: {
                    "Value": flow,
                    "Unit": "kg"
                }
                for name, flow in hourly_liquid_masses.items()
            },
            pump_table: {
                "Efficiency": {
                    "Value": efficiency,
                    "Unit": "-"
                },
                "Nominal pressure drop": {
                    "Value": nominal_pressure_drop,
                    "Unit": "bar"
                },
                "Minimum flowrate ratio": {
                    "Value": minimum_flowrate_ratio,
                    "Unit": "-"
                },
                "Nominal flowrate per unit": {
                    "Value": nominal_flowrate_per_unit,
                    "Unit": "kg/h"
                },
                "Steel mass per unit": {
                    "Value": steel_mass_per_unit,
                    "Unit": "kg"
                },
            },
            "Main Stream": {},
        }

        if pump_independent_from_year is not None:
            self.inp[pump_table]["Is independent from year"] = {"Value": pump_independent_from_year, "Unit": "-"}
        if main_stream_independent_from_year is not None:
            self.inp["Main Stream"]["Is independent from year"] = {"Value": main_stream_independent_from_year, "Unit": "-"}


@pytest.mark.parametrize(
    "case",
    [
        {
            "input": {
                "suffix": None,
                "relative_years": np.array([0, 1]),
                "ones_years": np.array([1, 1]),
                "capacity_factor": 0.9,
                "hourly_liquid_masses": {
                    "Cooler condenser coolant": {0: np.linspace(0., 1000., 8760),
                                                 1: np.linspace(0., 1500., 8760)},
                    "Compressor coolant": {0: np.linspace(0., 200., 8760),
                                           1: np.linspace(0., 300., 8760)},
                },
                "efficiency": 0.75,
                "nominal_pressure_drop": 2.,
                "minimum_flowrate_ratio": 0.3,
                "nominal_flowrate_per_unit": 800.,
                "steel_mass_per_unit": 50.,
                "pump_independent_from_year": None,
                "main_stream_independent_from_year": None,
            },
            "expected": {
                "number_units": Quantity(3, '-'),
                "hourly_pumping_energy": {0: {'first': Quantity(30814.46949352681, 'J'),
                                              'last': Quantity(142659.58098854998, 'J')},
                                          1: {'first': Quantity(30814.46949352681, 'J'),
                                              'last': Quantity(481476.0858363563, 'J')}},
                "yearly_pumping_energy": Quantity(np.array([390539098.299536, 1021985640.3921214]), 'J'),
                "total_pumping_energy": Quantity(1412524738.6916575, 'J'),
                "total_steel": Quantity(150., 'kg'),
            },
        },
        {
            "input": {
                "suffix": None,
                "relative_years": np.array([0, 1, 2]),
                "ones_years": np.array([1, 1, 1]),
                "capacity_factor": 0.9,
                # Only year 0 is used: years 1 and 2 must be ignored
                "hourly_liquid_masses": {
                    "Cooler condenser coolant": {0: np.linspace(0., 1000., 8760),
                                                 1: np.linspace(0., 5000., 8760),
                                                 2: np.linspace(0., 5000., 8760)},
                    "Compressor coolant": {0: np.linspace(0., 200., 8760),
                                           1: np.linspace(0., 5000., 8760),
                                           2: np.linspace(0., 5000., 8760)},
                },
                "efficiency": 0.75,
                "nominal_pressure_drop": 2.,
                "minimum_flowrate_ratio": 0.3,
                "nominal_flowrate_per_unit": 800.,
                "steel_mass_per_unit": 50.,
                # Pump flag takes precedence over Main Stream flag
                "pump_independent_from_year": 1,
                "main_stream_independent_from_year": 0,
            },
            "expected": {
                "number_units": Quantity(2, '-'),
                "hourly_pumping_energy": {year: {'first': Quantity(20542.979662351205, 'J'),
                                                 'last': Quantity(320984.0572242375, 'J')}
                                          for year in [0, 1, 2]},
                "yearly_pumping_energy": Quantity(np.array([681323760.2614143, 681323760.2614143, 681323760.2614143]), 'J'),
                "total_pumping_energy": Quantity(2043971280.7842429, 'J'),
                "total_steel": Quantity(100., 'kg'),
            },
        },
        {
            "input": {
                "suffix": "@ A",
                "relative_years": np.array([0, 1]),
                "ones_years": np.array([1, 1]),
                "capacity_factor": 0.9,
                "hourly_liquid_masses": {
                    "Cooler condenser coolant": {0: np.linspace(0., 400., 8760),
                                                 1: np.linspace(0., 5000., 8760)},
                },
                "efficiency": 0.75,
                "nominal_pressure_drop": 2.,
                "minimum_flowrate_ratio": 0.3,
                "nominal_flowrate_per_unit": 800.,
                "steel_mass_per_unit": 50.,
                "pump_independent_from_year": None,
                "main_stream_independent_from_year": 1,
            },
            "expected": {
                "number_units": Quantity(1, '-'),
                "hourly_pumping_energy": {year: {'first': Quantity(23110.852120145097, 'J'),
                                                 'last': Quantity(106994.6857414125, 'J')}
                                          for year in [0, 1]},
                "yearly_pumping_energy": Quantity(np.array([292904323.7246519, 292904323.7246519]), 'J'),
                "total_pumping_energy": Quantity(585808647.4493037, 'J'),
                "total_steel": Quantity(50., 'kg'),
            },
        },
    ],
    ids=[
        "Year-dependent flows",
        "Independent from year - Pump flag",
        "Instance suffix - Main Stream flag",
    ]
)
def test_pump_plugin(case):
    """Check Pump_Plugin calculates number of units, pumping energy and steel mass correctly."""

    # Unpack inputs from case
    dcf = DummyDCF(**case["input"])

    # Run plugin
    plugin = Pump_Plugin(dcf, print_info=False, instance_suffix=case["input"]["suffix"])
    expected = case["expected"]
    tol = 1e-12

    assert plugin.number_units.base_value == expected["number_units"].base_value

    assert set(plugin.hourly_pumping_energy.keys()) == set(expected["hourly_pumping_energy"].keys())
    for year, values in expected["hourly_pumping_energy"].items():
        assert plugin.hourly_pumping_energy[year].unit['J'][0] == pytest.approx(values['first'].unit['J'], rel=tol, abs=tol)
        assert plugin.hourly_pumping_energy[year].unit['J'][-1] == pytest.approx(values['last'].unit['J'], rel=tol, abs=tol)

    np.testing.assert_allclose(plugin.yearly_pumping_energy.base_value, expected["yearly_pumping_energy"].base_value, rtol=tol, atol=tol,)
    assert plugin.total_pumping_energy.base_value == pytest.approx(expected["total_pumping_energy"].base_value, rel=tol, abs=tol)
    assert plugin.total_steel.base_value == pytest.approx(expected["total_steel"].base_value, rel=tol, abs=tol)
