import pytest

from pyH2A.run_pyH2A import pyH2A
from pyH2A.Utilities.Unit_Handler import Quantity
from tests.Utilities.check_dicts_for_testing import check_dicts


@pytest.mark.parametrize(
    'input_file, levelized_cost',
    [
        ('Thermal/upper_level_files/thermal_three_year_construction_test.md', 3.269816453620118),
        ('PV_E/upper_level_files/pv_e_short_plant_life_test.md', 5.980457394554259),
        ('PEC/upper_level_files/pec_basis_year_test.md', 185.1663579407551),
    ],
    ids = [
        'Three_Year_Construction',
        'Replacement_Interval_Equal_To_Plant_Life',
        'Basis_Year_Before_Reference_Year',
    ],
)
def test_cash_flow_settings(input_file: str,
                            levelized_cost: float) -> None:
    '''End-to-end test of the cash flow with settings that differ from the
    defaults. The ground truths were calculated with a separate
    year-by-year reimplementation of the cash flow.'''

    ground_truth = {
        'Value': Quantity(levelized_cost, 'USD/kg[H2]'),
        'Processed': {'Value'},
    }

    result = pyH2A(
        f'src/tests/end_to_end/{input_file}',
        'src/tests/end_to_end/',
    )
    dependent_variables = result.base_case.inp['Dependent Variables']

    check_dicts(dependent_variables['Levelized cost'], ground_truth, tolerance = 1e-9)


@pytest.mark.parametrize(
    'input_file, message',
    [
        ('thermal_incomplete_construction_test.md', 'sum to 80.00%'),
        ('thermal_invalid_reference_year_test.md', 'Reference year > Value\' is 2024'),
        ('thermal_invalid_plugin_order_test.md', 'Workflow > Replacement_Plugin > Position'),
    ],
    ids = [
        'Incomplete_Construction_Spending',
        'Reference_Year_Outside_Price_Indices',
        'Consumables_After_Operating_Costs',
    ],
)
def test_invalid_settings(input_file: str,
                          message: str) -> None:
    '''Settings which would give a wrong levelized cost raise an error.'''

    with pytest.raises(ValueError, match = message):
        pyH2A(
            f'src/tests/end_to_end/Thermal/upper_level_files/{input_file}',
            'src/tests/end_to_end/',
        )


if __name__ == '__main__':
    test_cash_flow_settings(
        'Thermal/upper_level_files/thermal_three_year_construction_test.md',
        3.269816453620118,
    )
