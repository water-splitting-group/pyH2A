import pytest
from pyH2A.run_pyH2A import pyH2A
from pyH2A.Utilities.Unit_Handler import Quantity

@pytest.mark.parametrize(
    "case",
    [
        {
            "input": {
                "input_file": "src/tests/end_to_end/PEC_Base_test.md",
                "output_directory": "src/tests/end_to_end/",
            },
            "expected": {
                "lcoh": Quantity(130.5028446490011, "USD/kg")
            },
        },
        {
            "input": {
                "input_file": "src/tests/end_to_end/PEC/upper_level_files/pec_capital_cost_test.md",
                "output_directory": "src/tests/end_to_end/",
            },
            "expected": {
                "lcoh": Quantity(131.99661254042002, "USD/kg")
            },
        },
        {
            "input": {
                "input_file": "src/tests/end_to_end/PEC/upper_level_files/pec_hourly_irradiation_test.md",
                "output_directory": "src/tests/end_to_end/",
            },
            "expected": {
                "lcoh": Quantity(18.956036447140804, "USD/kg")
            },
        },
        {
            "input": {
                "input_file": "src/tests/end_to_end/PEC/upper_level_files/pec_labor_operating_cost_test.md",
                "output_directory": "src/tests/end_to_end/",
            },
            "expected": {
                "lcoh": Quantity(132.3328434220728, "USD/kg")
            },
        },
        {
            "input": {
                "input_file": "src/tests/end_to_end/PEC/upper_level_files/pec_multiple_modules_test.md",
                "output_directory": "src/tests/end_to_end/",
            },
            "expected": {
                "lcoh": Quantity(129.82946847709158, "USD/kg")
            },
        },
        {
            "input": {
                "input_file": "src/tests/end_to_end/PEC/upper_level_files/pec_other_fixed_operating_cost_test.md",
                "output_directory": "src/tests/end_to_end/",
            },
            "expected": {
                "lcoh": Quantity(137.56007604518146, "USD/kg")
            },
        },
        {
            "input": {
                "input_file": "src/tests/end_to_end/PEC/upper_level_files/pec_pec_test.md",
                "output_directory": "src/tests/end_to_end/",
            },
            "expected": {
                "lcoh": Quantity(51.132075382465636, "USD/kg")
            },
        },
        {
            "input": {
                "input_file": "src/tests/end_to_end/PEC/upper_level_files/pec_production_test.md",
                "output_directory": "src/tests/end_to_end/",
            },
            "expected": {
                "lcoh": Quantity(238.76363876393444, "USD/kg")
            },
        },
        {
            "input": {
                "input_file": "src/tests/end_to_end/PEC/upper_level_files/pec_replacement_test.md",
                "output_directory": "src/tests/end_to_end/",
            },
            "expected": {
                "lcoh": Quantity(132.88408240961368, "USD/kg")
            },
        },
        {
            "input": {
                "input_file": "src/tests/end_to_end/PEC/upper_level_files/pec_solar_concentartor_test.md",
                "output_directory": "src/tests/end_to_end/",
            },
            "expected": {
                "lcoh": Quantity(84.43629546075687, "USD/kg")
            },
        },
        {
            "input": {
                "input_file": "src/tests/end_to_end/PEC/upper_level_files/pec_variable_operating_cost_test.md",
                "output_directory": "src/tests/end_to_end/",
            },
            "expected": {
                "lcoh": Quantity(391.5646592662283, "USD/kg")
            },
        },
    ],
    ids=[
        "PEC_Base_Main",
        "PEC_Capital_Cost_Plugin",
        "PEC_Hourly_Irradiation_Plugin",
        "PEC_Labor_Operating_Cost_plugin",
        "PEC_Multiple_Modules_plugin",
        "PEC_Other_Fixed_Operating_Cost_plugin",
        "PEC_PEC_Plugin",
        "PEC_Production_Plugin",
        "PEC_Replacement_Plugin",
        "PEC_Solar_concentrator_Plugin",
        "PEC_Variable_operating_Cost_plugin",
    ]
)
def test_e2e_lcoh(case):
    """
    End-to-end regression test for Levelized Cost of Hydrogen (LCOH).

    This test runs the full pyH2A workflow using reference PEC_Base_test.md 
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