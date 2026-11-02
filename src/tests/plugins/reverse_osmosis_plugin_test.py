import pytest
import numpy as np
from pyH2A.Plugins.Reverse_Osmosis_Plugin import Reverse_Osmosis_Plugin
from pyH2A.Utilities.Unit_Handler.quantity import Quantity
from pyH2A.Utilities.functional_unit import resolve_functional_unit


class DummyDCF:
    """DCF object for Reverse_Osmosis_Plugin with configurable inputs."""

    def __init__(
        self, 
        operation_years_relative,
        dummy_demand, 
        power_demand_kWh_per_m3, 
        operating_time_fraction, 
        recovery_rate,
        device_output,
    ):
        self.functional_unit = resolve_functional_unit('kg[H2]')
        self.inp = {
            "Time": {
                "Years": {
                    "Value": operation_years_relative,
                    "Unit": "-",   
                    "Processed": "Yes",                    
                },
            },               
            "Purified Water Yearly Demand": {
                "Dummy demand": {
                    "Value": dummy_demand, 
                    "Unit": "kg",
                    "Processed": "Yes"
                },             
            },
            "Reverse Osmosis": {
                "Power demand": {
                    "Value": power_demand_kWh_per_m3,
                    "Unit": "kWh / m3",
                },
                "Average operating time fraction": {
                    "Value": operating_time_fraction,
                    "Unit": "-"
                },
                "Recovery rate": {
                    "Value": recovery_rate,
                    "Unit": "-"
                },
                "Device output": {
                    "Value": device_output,
                    "Unit": "m3/year"
                },                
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
                "dummy_demand": np.array([40500.0, 42750.0]),
                "power_demand_kWh_per_m3": 10.0,          
                "operating_time_fraction": 1.,                  
                "recovery_rate": 0.1,    
                "device_output": 500,                
            },
            "expected": {
                "electricity_demand_by_year": Quantity(np.array([4062.4544742442554, 
                                                             4288.146389480048]), 
                                                   "kWh"),
                "maximum_sea_water_processing_flowrate": Quantity(0.04895144280228365, "m3/h"),
                "number_of_devices": Quantity(1, "-")
            },
        }
    ]
)
def test_reverse_osmosis_plugin(case):
    """Test Reverse_Osmosis_Plugin using base inputs (direct names style)."""
    
    # Unpack inputs from case
    dcf = DummyDCF(**case["input"])

    # Run plugin
    plugin = Reverse_Osmosis_Plugin(dcf, print_info=False)
    expected = case["expected"]

    # Tolerance (very small)
    tolerance = 1e-12

    np.testing.assert_allclose(
        plugin.electricity_demand_by_year.unit["kWh"],
        expected["electricity_demand_by_year"].unit["kWh"],
        rtol=tolerance, 
        atol=tolerance
    )

    assert plugin.maximum_sea_water_processing_flowrate.unit["m3/h"] == pytest.approx(
        expected["maximum_sea_water_processing_flowrate"].unit["m3/h"],
        abs=tolerance
    )

    assert plugin.number_of_devices.unit["-"] == pytest.approx(
        expected["number_of_devices"].unit["-"],
        abs=tolerance
    )

    
