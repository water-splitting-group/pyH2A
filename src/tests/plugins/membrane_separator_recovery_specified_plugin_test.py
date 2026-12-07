import pytest
from pyH2A.Plugins.Membrane_Separator_Recovery_Specified_Plugin import Membrane_Separator_Recovery_Specified_Plugin
from pyH2A.Plugins import Membrane_Separator_Recovery_Specified_Plugin as membrane_separator_recovery_specified_module
from pyH2A.Utilities.Unit_Handler.quantity import Quantity
from pyH2A.Utilities.functional_unit import resolve_functional_unit
from tests.Utilities.check_dicts_for_testing import check_dicts
import numpy as np


class DummyDCF:
    """DCF object for Membrane_Separator_Recovery_Specified_Plugin with configurable inputs."""

    def __init__(self, 
                 relative_years, 
                 key_species, 
                 recovery, 
                 permeate_pressure, 
                 permeances, 
                 independent_from_year, 
                 temperature, 
                 pressure, 
                 mass_fraction, 
                 hourly_mass_flow
    ):

        self.functional_unit = resolve_functional_unit('kg[H2]')
        self.inp = {
            "Time": {
                "Years": {
                    "Value": {'Operation years relative': relative_years},
                    "Unit": "-"
                },
            },
            "Membrane Separator": {
                "Key recovered species": {
                    "Value": key_species,
                    "Unit": "-"
                },
                "Key species recovery": {
                    "Value": recovery,
                    "Unit": "-"
                },
                "Permeate pressure": {
                    "Value": permeate_pressure,
                    "Unit": "bar"
                },
            },
            "Membrane Permeances": {
                species: {
                    "Value": permeance,
                    "Unit": "mol/s/Pa/m2"
                } for species, permeance in permeances.items()
            },
            "Main Stream": {
                "Temperature": {
                    "Value": temperature,
                    "Unit": "degC"
                },
                "Pressure": {
                    "Value": pressure,
                    "Unit": "bar"
                },
                "Mass fraction": {
                    "Value": mass_fraction,
                    "Unit": "-"
                },
                "Mass flow (hourly)": {
                    "Value": hourly_mass_flow,
                    "Unit": "kg"
                },
            },
        }
        if independent_from_year is not None:
            self.inp["Main Stream"]["Is independent from year"] = {"Value": independent_from_year, "Unit": "-"}


@pytest.mark.parametrize(
    "case",
    [
        {
            "input": {
                "relative_years": np.array([0, 1]),
                "key_species": "H2",
                "recovery": 0.9,
                "permeate_pressure": 1.,
                "permeances": {"H2": 1e-6, "O2": 2e-8, "H2O": 5e-8},
                "independent_from_year": None,
                "temperature": {year: np.full(3, 40.) for year in [0, 1]},
                "pressure": 20.,
                "mass_fraction": {year: {'H2': np.full(3, 0.3), 'O2': np.full(3, 0.3), 'H2O': np.full(3, 0.4)} for year in [0, 1]},
                "hourly_mass_flow": {0: np.array([0., 1., 2.]),
                                     1: np.array([2., 3., 0.])},
            },
            "expected": {
                "membrane_area": Quantity(3 * 0.05300036937744637, 'm2'),
                "hourly_key_purity": {year: Quantity(np.full(3, 0.9366910883463179), '-') for year in [0, 1]},
                "hourly_separation_factor": {year: {'O2': Quantity(np.full(3, 44.23100830083342), '-'),
                                                    'H2O': Quantity(np.full(3, 17.763044035017245), '-')}
                                             for year in [0, 1]},
                "outlet_pressure": Quantity(1., 'bar'),
                "outlet_mass_fraction": {year: {'H2': Quantity(np.full(3, 0.5930987527945093), '-'),
                                                'O2': Quantity(np.full(3, 0.11141978552099378), '-'),
                                                'H2O': Quantity(np.full(3, 0.29548146168449696), '-')}
                                         for year in [0, 1]},
                "hourly_mass_flow": {0: Quantity(0.4552361621531631 * np.array([0., 1., 2.]), 'kg'),
                                     1: Quantity(0.4552361621531631 * np.array([2., 3., 0.]), 'kg')},
                "outlet_enthalpy": {year: Quantity(np.full(3, -3832315.3500708085), 'J/kg') for year in [0, 1]},
            },
        },
        {
            "input": {
                "relative_years": np.array([0, 1, 2]),
                "key_species": "H2",
                "recovery": 0.8,
                "permeate_pressure": 2.,
                "permeances": {"H2": 1e-6, "H2O": 5e-8},
                "independent_from_year": 1,
                "temperature": {0: np.full(2, 85.)},
                "pressure": 20.,
                "mass_fraction": {0: {'H2': np.full(2, 0.5), 'H2O': np.full(2, 0.5)}},
                "hourly_mass_flow": {0: np.array([10., 20.])},
            },
            "expected": {
                "membrane_area": Quantity(20 * 0.04670067736659411, 'm2'),
                "hourly_key_purity": {year: Quantity(np.full(2, 0.9744116213622265), '-') for year in [0, 1, 2]},
                "hourly_separation_factor": {year: {'H2O': Quantity(np.full(2, 17.307178890851283), '-')} for year in [0, 1, 2]},
                "outlet_pressure": Quantity(2., 'bar'),
                "outlet_mass_fraction": {year: {'H2': Quantity(np.full(2, 0.8099378112436517), '-'),
                                                'H2O': Quantity(np.full(2, 0.19006218875634834), '-')}
                                         for year in [0, 1, 2]},
                "hourly_mass_flow": {year: Quantity(0.49386507759874043 * np.array([10., 20.]), 'kg') for year in [0, 1, 2]},
                "outlet_enthalpy": {year: Quantity(np.full(2, -1836469.2930839753), 'J/kg') for year in [0, 1, 2]},
            },
        },
        {
            "input": {
                "relative_years": np.array([0]),
                "key_species": "O2",
                "recovery": 0.5,
                "permeate_pressure": 3.,
                "permeances": {"H2": 1e-6, "O2": 2e-7, "H2O": 3e-6},
                "independent_from_year": None,
                "temperature": {0: np.full(2, 85.)},
                "pressure": 30.,
                "mass_fraction": {0: {'H2': np.full(2, 0.1), 'O2': np.full(2, 0.7), 'H2O': np.full(2, 0.2)}},
                "hourly_mass_flow": {0: np.array([1., 4.])},
            },
            "expected": {
                "membrane_area": Quantity(4 * 0.010130514898893824, 'm2'),
                "hourly_key_purity": {0: Quantity(np.full(2, 0.17799593309967449), '-')},
                "hourly_separation_factor": {0: {'H2': Quantity(np.full(2, 0.2275070896162019), '-'),
                                                 'H2O': Quantity(np.full(2, 0.09875827121890203), '-')}},
                "outlet_pressure": Quantity(3., 'bar'),
                "outlet_mass_fraction": {0: {'H2': Quantity(np.full(2, 0.13279104793052668), '-'),
                                             'O2': Quantity(np.full(2, 0.5705068347030012), '-'),
                                             'H2O': Quantity(np.full(2, 0.296702117366472), '-')}},
                "hourly_mass_flow": {0: Quantity(0.6134895827886186 * np.array([1., 4.]), 'kg')},
                "outlet_enthalpy": {0: Quantity(np.full(2, -3806329.262483544), 'J/kg')},
            },
        },
    ],
    ids=[
        "H2 key - three species - year-dependent",
        "H2 key - Electrolyzer-like feed - independent from year",
        "O2 key - more permeable species present",
    ]
)
def test_membrane_separator_recovery_specified_plugin(case, capsys):
    """Check Membrane_Separator_Recovery_Specified_Plugin calculates the membrane area and the permeate stream correctly."""

    # Unpack inputs from case
    dcf = DummyDCF(**case["input"])

    # Run plugin    
    plugin = Membrane_Separator_Recovery_Specified_Plugin(dcf, print_info=False)
    expected = case["expected"]

    # Tolerance (very small)    
    tolerance = 1e-12

#    assert 'Warning' not in capsys.readouterr().out
    assert plugin.membrane_area.base_value == pytest.approx(
        expected["membrane_area"].base_value, 
        abs=tolerance
    )

    check_dicts(plugin.hourly_key_purity, expected["hourly_key_purity"])
    check_dicts(plugin.hourly_separation_factor, expected["hourly_separation_factor"])

    assert plugin.outlet_pressure.unit['Pa'] == pytest.approx(
        expected["outlet_pressure"].unit['Pa'], 
        abs=tolerance
    )

    check_dicts(plugin.outlet_mass_fraction, expected["outlet_mass_fraction"])
    check_dicts(plugin.hourly_mass_flow, expected["hourly_mass_flow"])
    check_dicts(plugin.outlet_enthalpy, expected["outlet_enthalpy"])



#def test_recovery_deviation_warning(monkeypatch, capsys):
#    """A stage cut off the root gives a recovery that deviates from the specified one: a warning is printed, the calculation goes on."""
#    original_solver = membrane_separator_recovery_specified_module.solve_stage_cut
#    monkeypatch.setattr(membrane_separator_recovery_specified_module, 'solve_stage_cut', lambda *args: original_solver(*args) * (1 + 1e-6))
#
#    dcf = DummyDCF(relative_years=np.array([0]), key_species="H2", recovery=0.9, permeate_pressure=1., permeances={"H2": 1e-6, "H2O": 5e-8},
#                   independent_from_year=None, temperature={0: np.full(2, 40.)}, pressure=20.,
#                   mass_fraction={0: {'H2': np.full(2, 0.5), 'H2O': np.full(2, 0.5)}}, hourly_mass_flow={0: np.array([1., 2.])})
#    Membrane_Separator_Recovery_Specified_Plugin(dcf, print_info=False)
#
#    assert capsys.readouterr().out.count('Warning') == 1
#    assert "Mass flow (hourly)" in dcf.inp["Main Stream"]
