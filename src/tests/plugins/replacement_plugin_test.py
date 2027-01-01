import pytest
import numpy as np
from pyH2A.Plugins.Replacement_Plugin import Replacement_Plugin
from pyH2A.Utilities.Unit_Handler.quantity import Quantity
from tests.Utilities.check_dicts_for_testing import check_dicts
from pyH2A.Utilities.functional_unit import resolve_functional_unit

class DummyDCF:
    """Minimal DCF object for Replacement_Plugin with simple variable-value inputs."""
    def __init__(
        self,
        plant_years_relative, 
        combined_inflator,
        inflation_correction,
        inflation_factor,               
        planned_replacement,
        unplanned_replacement,
    ):
        self.functional_unit = resolve_functional_unit('kg[H2]')
        self.inp = {
            "Time": {
                "Years": {
                    "Value": plant_years_relative,
                    "Unit": "-",
                    "Processed": {"Value"},
                },
            },

            "Inflation": {
                "Combined inflator": {
                    "Value": combined_inflator,
                    "Unit": "-"
                },
                "Inflation correction": {
                    "Value": inflation_correction,
                    "Unit": "-"
                },
                "Inflation factor full": {
                    "Value": inflation_factor,
                    "Unit": "-",
                    "Processed": {"Value"},                                        
                },                
            },                              
            "Planned Replacement": {
                key: {"Cost_Value": value["cost"],
                      "Cost_Unit": "USD", 
                      "Frequency_Value": value["frequency"],
                      "Frequency_Unit": "year"}
                for key, value in planned_replacement.items()
            },
            "Dummy Left Unplanned Replacement Dummy Right": {
                key: {"Value": value, 
                      "Unit":"USD"} 
                for key, value in unplanned_replacement.items()
            }
        }
        

@pytest.mark.parametrize(
    "case",
    [
        {
            "input": {
                "plant_years_relative":{
                    "Plant years relative": np.arange(1, 11), 
                    "Start index": 2},
                "combined_inflator": 1.0,
                "inflation_correction": 1.0,
                "inflation_factor": np.ones(10),
                "planned_replacement": {
                    "Electrolyzer Stack": {
                        "cost": 5000.,
                        "frequency": 5.
                    },
                    "Valve": {
                        "cost": 2000.,
                        "frequency": 3.
                    },
                },
                "unplanned_replacement": {
                    "Misc": 1000.
                },
            },
            "expected": {
                "yearly": Quantity(np.array([0.,
                                             0., 
                                              3000., 
                                              1000., 
                                              6000., 
                                              3000., 
                                              1000., 
                                              1000., 
                                              3000., 
                                              6000.]), "USD"),
                "unplanned_contributions": {
                    'Data': {
                        'Dummy Left Unplanned Replacement Dummy Right': Quantity(8000.0, 'USD'),
                    },
                    'Table Group': 'Unplanned Replacement',
                    'Total': Quantity(8000.0, 'USD'),
                },
                "contributions": {
                    'Data': {
                        'Electrolyzer Stack': Quantity(10000.0, 'USD'),
                        'Unplanned Replacement': Quantity(8000.0, 'USD'),
                        'Valve': Quantity(6000.0, 'USD')
                    },
                    'Table Group': 'Replacement Costs',
                    'Total': Quantity(24000.0, 'USD')
                }
            },
        }
    ]
)
def test_replacement_plugin(case):
    """Test Replacement_Plugin using base inputs (direct names style)."""

    # Unpack inputs from case
    dcf = DummyDCF(**case["input"])

    # Run plugin
    plugin = Replacement_Plugin(dcf, print_info=False)
    expected = case["expected"]

    # Tolerance (very small)
    tolerance = 1e-12

    np.testing.assert_allclose(
        plugin.yearly_inflated.unit['USD'],
        expected["yearly"].unit['USD'],
        atol=tolerance
    )

    check_dicts(plugin.contributions, expected["contributions"], tolerance)
    check_dicts(
        dcf.inp['Unplanned Replacement']['Contributions']['Value'],
        expected["unplanned_contributions"],
        tolerance,
    )


def test_consumables_and_depreciation() -> None:
    '''Consumables are variable operating costs, and other replacements are
    depreciated over their replacement interval, but not longer than 7 years.
    '''

    # MACRS depreciation of 100 USD over 3 and 7 years.
    three_year_schedule = np.array([33.33, 44.45, 14.81, 7.41, 0., 0., 0., 0., 0.])
    seven_year_schedule = np.array([14.29, 24.49, 17.49, 12.49, 8.93, 8.92, 8.93, 4.46, 0.])
    expected_charge = np.zeros(20)
    expected_charge[3:12] += three_year_schedule
    expected_charge[6:15] += three_year_schedule
    expected_charge[9:18] += three_year_schedule
    expected_charge[12:20] += three_year_schedule[:8]
    expected_charge[15:20] += three_year_schedule[:5]
    expected_charge[18:20] += three_year_schedule[:2]
    expected_charge[10:19] += seven_year_schedule
    # The last year includes everything which is not depreciated before.
    expected_charge[19] = 700 - expected_charge[:19].sum()

    expected_refills = np.full(20, 400.)
    expected_refills[0] = 300.

    dcf = DummyDCF(
        plant_years_relative = {
            'Plant years relative': np.arange(20),
            'Operation years relative': np.arange(20),
            'Start index': 0,
        },
        combined_inflator = 1.0,
        inflation_correction = 1.0,
        inflation_factor = np.ones(20),
        planned_replacement = {
            'Consumable': {'cost': 100., 'frequency': 0.25},
            'Three years': {'cost': 100., 'frequency': 3.},
            'Ten years': {'cost': 100., 'frequency': 10.},
        },
        unplanned_replacement = {'None': 0.},
    )
    plugin = Replacement_Plugin(dcf, print_info = False)
    refills = dcf.inp['Other Variable Operating Cost - Consumables']['Refills (yearly cost)']
    replacement = dcf.inp['Replacement']

    check_dicts({'Value': refills['Value']}, {'Value': Quantity(expected_refills, 'USD')})
    check_dicts(
        {'Value': replacement['Depreciation charge']['Value']},
        {'Value': Quantity(expected_charge, 'USD')},
        tolerance = 1e-9,
    )
    check_dicts(
        {'Total': plugin.contributions['Total']},
        {'Total': Quantity(700., 'USD')},
    )


def test_zero_replacement_frequency() -> None:
    '''A replacement frequency of zero raises an error with its location.'''

    dcf = DummyDCF(
        plant_years_relative = {
            'Plant years relative': np.arange(20),
            'Operation years relative': np.arange(20),
            'Start index': 0,
        },
        combined_inflator = 1.0,
        inflation_correction = 1.0,
        inflation_factor = np.ones(20),
        planned_replacement = {'Consumable': {'cost': 100., 'frequency': 0.}},
        unplanned_replacement = {'None': 0.},
    )

    with pytest.raises(ValueError, match = 'Planned Replacement > Consumable > Frequency_Value'):
        Replacement_Plugin(dcf, print_info = False)
