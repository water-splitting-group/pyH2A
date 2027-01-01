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
                "lcoh": Quantity(139.26128721778832, "USD/kg")
            },
        },
        {
            "input": {
                "input_file": "src/tests/end_to_end/PEC/upper_level_files/pec_capital_cost_test.md",
                "output_directory": "src/tests/end_to_end/",
            },
            "expected": {
                "lcoh": Quantity(140.76142751007507, "USD/kg")
            },
        },
        {
            "input": {
                "input_file": "src/tests/end_to_end/PEC/upper_level_files/pec_hourly_irradiation_test.md",
                "output_directory": "src/tests/end_to_end/",
            },
            "expected": {
                "lcoh": Quantity(20.217923670305392, "USD/kg")
            },
        },
        {
            "input": {
                "input_file": "src/tests/end_to_end/PEC/upper_level_files/pec_labor_operating_cost_test.md",
                "output_directory": "src/tests/end_to_end/",
            },
            "expected": {
                "lcoh": Quantity(141.09128599086006, "USD/kg")
            },
        },
        {
            "input": {
                "input_file": "src/tests/end_to_end/PEC/upper_level_files/pec_multiple_modules_test.md",
                "output_directory": "src/tests/end_to_end/",
            },
            "expected": {
                "lcoh": Quantity(138.58791104587883, "USD/kg")
            },
        },
        {
            "input": {
                "input_file": "src/tests/end_to_end/PEC/upper_level_files/pec_other_fixed_operating_cost_test.md",
                "output_directory": "src/tests/end_to_end/",
            },
            "expected": {
                "lcoh": Quantity(146.3185186139687, "USD/kg")
            },
        },
        {
            "input": {
                "input_file": "src/tests/end_to_end/PEC/upper_level_files/pec_pec_test.md",
                "output_directory": "src/tests/end_to_end/",
            },
            "expected": {
                "lcoh": Quantity(56.566436853890366, "USD/kg")
            },
        },
        {
            "input": {
                "input_file": "src/tests/end_to_end/PEC/upper_level_files/pec_production_test.md",
                "output_directory": "src/tests/end_to_end/",
            },
            "expected": {
                "lcoh": Quantity(254.81069696990838, "USD/kg")
            },
        },
        {
            "input": {
                "input_file": "src/tests/end_to_end/PEC/upper_level_files/pec_replacement_test.md",
                "output_directory": "src/tests/end_to_end/",
            },
            "expected": {
                "lcoh": Quantity(141.82703876023524, "USD/kg")
            },
        },
        {
            "input": {
                "input_file": "src/tests/end_to_end/PEC/upper_level_files/pec_solar_concentartor_test.md",
                "output_directory": "src/tests/end_to_end/",
            },
            "expected": {
                "lcoh": Quantity(89.91502189577733, "USD/kg")
            },
        },
        {
            "input": {
                "input_file": "src/tests/end_to_end/PEC/upper_level_files/pec_variable_operating_cost_test.md",
                "output_directory": "src/tests/end_to_end/",
            },
            "expected": {
                "lcoh": Quantity(417.83998697258994, "USD/kg")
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