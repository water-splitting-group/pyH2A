import pytest
import numpy as np
from pyH2A.Plugins.Stored_Power_Electrolysis_Plugin import Stored_Power_Electrolysis_Plugin
from pyH2A.Utilities.Unit_Handler.quantity import Quantity
from pyH2A.Utilities.functional_unit import resolve_functional_unit

class DummyDCF:
    """Minimal DCF for Stored_Power_Electrolysis_Plugin with variable-value inputs."""

    def __init__(
        self,
        operation_years_relative,
        fraction_stored_power_for_electrolysis,
        electrolyzer_nominal_power_kW,
        electrolyzer_power_increase_per_year,
        electrolyzer_min_capacity,
        electrolyzer_conversion_efficiency,
        electrolyzer_replacement_time_h,
        electrolyzer_yearly_H2_production_kg,
        yearly_operation_data_year, 
        yearly_operation_data_production, 
        yearly_operation_data_duration, 
        stored_power_daily_kWh,
    ):

        self.functional_unit = resolve_functional_unit('kg[H2]')
        self.inp = {
            "Time": {
                "Years": {
                    "Value": operation_years_relative,
                    "Unit": "-",   
                    "Processed": {"Value"},                    
                },
            },                 
            "Electrolysis Using Stored Power": {
                "Fraction of stored power used for electrolysis": {
                    "Value" : fraction_stored_power_for_electrolysis, 
                    "Unit" : "-"
                }
            },
            "Electrolyzer": {
                "Nominal power": {
                    "Value": electrolyzer_nominal_power_kW, 
                    "Unit" : "kW"
                    },
                "Power requirement increase per year": {
                    "Value": electrolyzer_power_increase_per_year, 
                    "Unit" : "-"
                    },
                "Minimum capacity": {
                    "Value": electrolyzer_min_capacity, 
                    "Unit" : "-"
                    },
                "Hydrogen yield per unit energy": {
                    "Value": electrolyzer_conversion_efficiency,
                    "Unit" : "kg/kWh"
                    },
                "Replacement time": {
                    "Value": electrolyzer_replacement_time_h, 
                    "Unit" : "h"},
                "H2 production (yearly)": {
                    "Value": electrolyzer_yearly_H2_production_kg, 
                    "Unit" : "kg",
                    "Processed": {"Value"}
                    },
                "Yearly operation data": {
                    "Year_Value" : yearly_operation_data_year, 
                    "Year_Unit" : "-", 
                    "Production_Value" : yearly_operation_data_production,
                    "Production_Unit" : "kg", 
                    "Duration_Value": yearly_operation_data_duration, 
                    "Duration_Unit" : "h", 
                    "Processed": {"Year_Value", "Production_Value", "Duration_Value"}
                    },
            },
            "Power Generation": {
                "Stored energy (daily)": {
                    "Value": stored_power_daily_kWh, 
                    "Unit" : "kWh",
                    "Processed": {"Value"}
                }
            },
        }

        

@pytest.mark.parametrize(
    "case",
    [
        {
            "input": {
                "operation_years_relative": {
                    'Operation years relative': np.arange(5, 7)
                },                      
                "fraction_stored_power_for_electrolysis": 0.8,
                "electrolyzer_nominal_power_kW": 500.0,
                "electrolyzer_power_increase_per_year": 0.02,
                "electrolyzer_min_capacity": 0.1,
                "electrolyzer_conversion_efficiency": 0.05,
                "electrolyzer_replacement_time_h": 4000.0,
                "electrolyzer_yearly_H2_production_kg": np.array([1.0, 8.0]),
                "yearly_operation_data_year": np.array([5, 6]),
                "yearly_operation_data_production": np.array([1., 8.]),
                "yearly_operation_data_duration": np.array([10., 80.]),             
                "stored_power_daily_kWh": {
                    5: np.array([1000.0, 1200.0, 0]),
                    6: np.array([900.0, 0, 700.0]),
                },
            },
            "expected": {
                "energy_consumption": Quantity(np.array([1760.0, 1280.0]), "kWh"),
                "replacement_frequency": Quantity(2.0, "year"),
                "new_h2_production": Quantity(np.array([80.7043112650326, 64.83016845991628]), "kg"),
            },
        }
    ],
)
def test_stored_power_electrolysis_plugin(case):
    """Test Stored_Power_Electrolysis_Plugin using variable-value inputs."""

    # Create DummyDCF
    dcf = DummyDCF(**case["input"])

    # Run plugin
    plugin = Stored_Power_Electrolysis_Plugin(dcf, print_info=False)
    expected = case["expected"]
    
    # Tolerance (very small)
    tolerance = 1e-12

    np.testing.assert_allclose(
        plugin.energy_consumption.unit['J'],
        expected["energy_consumption"].unit['J'],
        rtol=tolerance,
        atol=tolerance,
    )
    
    assert plugin.replacement_frequency.unit['s'] == pytest.approx(
        expected["replacement_frequency"].unit['s'],
        abs=tolerance,
    )
    
    np.testing.assert_allclose(
        plugin.new_h2_production.unit['kg'],
        expected["new_h2_production"].unit['kg'],
        rtol=tolerance,
        atol=tolerance,
    )
