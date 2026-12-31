import pytest
from pyH2A.run_pyH2A import pyH2A
from pyH2A.Utilities.Unit_Handler import Quantity

@pytest.mark.parametrize(
    "case",
    [
        {
            "input": {
                "input_file": "src/tests/end_to_end/PV_E_Base_test.md",
                "output_directory": "src/tests/end_to_end/",
            },
            "expected": {
                "lcoh": Quantity(4.2401616082777895, "USD/kg")
            },
        },
        {
            "input": {
                "input_file": "src/tests/end_to_end/PV_E/upper_level_files/pv_e_battery_test.md",
                "output_directory": "src/tests/end_to_end/",
            },
            "expected": {
                "lcoh": Quantity(43.004672611048825, "USD/kg")
            },
        },
        {
            "input": {
                "input_file": "src/tests/end_to_end/PV_E/upper_level_files/pv_e_electrolyzer_test.md",
                "output_directory": "src/tests/end_to_end/",
            },
            "expected": {
                "lcoh": Quantity(6.628874639236776, "USD/kg")
            },
        },
        {
            "input": {
                "input_file": "src/tests/end_to_end/PV_E/upper_level_files/pv_e_hourly_irradiation_test.md",
                "output_directory": "src/tests/end_to_end/",
            },
            "expected": {
                "lcoh": Quantity(19.20362205727293, "USD/kg")
            },
        },
        {
            "input": {
                "input_file": "src/tests/end_to_end/PV_E/upper_level_files/pv_e_multiple_modules_test.md",
                "output_directory": "src/tests/end_to_end/",
            },
            "expected": {
                "lcoh": Quantity(4.194786651247387, "USD/kg")
            },
        },
        {
            "input": {
                "input_file": "src/tests/end_to_end/PV_E/upper_level_files/pv_e_photovoltaic_test.md",
                "output_directory": "src/tests/end_to_end/",
            },
            "expected": {
                "lcoh": Quantity(2.649781891206769, "USD/kg")
            },
        },
        {
            "input": {
                "input_file": "src/tests/end_to_end/PV_E/upper_level_files/pv_e_power_management_test.md",
                "output_directory": "src/tests/end_to_end/",
            },
            "expected": {
                "lcoh": Quantity(3.8067891736507553, "USD/kg")
            },
        },
        {
            "input": {
                "input_file": "src/tests/end_to_end/PV_E/upper_level_files/pv_e_reverse_osmosis_test.md",
                "output_directory": "src/tests/end_to_end/",
            },
            "expected": {
                "lcoh": Quantity(3.3687474863816242, "USD/kg")
            },
        },
        {
            "input": {
                "input_file": "src/tests/end_to_end/PV_E/upper_level_files/pv_e_stored_power_electrolysis_test.md",
                "output_directory": "src/tests/end_to_end/",
            },
            "expected": {
                "lcoh": Quantity(7.146654387177101, "USD/kg")
            },
        },
    ],
    ids=[
        "PV_E_Base_Main",
        "PV_E_Battery_Plugin",
        "PV_E_Electrolyzer_Plugin",
        "PV_E_Hourly_irradiation_Plugin",
        "PV_E_Multiple_Modules_Plugin",
        "PV_E_Photovoltaic_Plugin",
        "PV_E_Power_Management_Plugin",
        "PV_E_Reverse_Osmosis_Plugin",
        "PV_E_Stored_Power_Electrolysis_Plugin",
    ]
)
def test_e2e_lcoh(case):
    """
    End-to-end regression test for Levelized Cost of Hydrogen (LCOH).

    This test runs the full pyH2A workflow using reference PV_E_Base_test.md 
    and its Upper Level input files and asserts that the computed LCOH 
    matches the master-branch reference value within tight numerical tolerance.

    Purpose:
    - Detect unintended economic logic changes
    - Detect numerical drift
    - Protect financial model stability
    """
    
    input_data = case["input"]
    
    result = pyH2A(
        input_data["input_file"], 
        input_data["output_directory"]
    )
    
    # Very strict tolerance to detect economic regression
    tolerance = 1e-13

    obtained = result.base_case.inp['Dependent Variables']['Levelized cost']['Value'].unit['USD/kg']
    expected = case["expected"]["lcoh"].unit['USD/kg']
    
    assert obtained == pytest.approx(
        expected,
        abs=tolerance
    )
