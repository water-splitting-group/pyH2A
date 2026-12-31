import pytest

from pyH2A.run_pyH2A import pyH2A
from pyH2A.Utilities.Unit_Handler import Quantity
from tests.Utilities.check_dicts_for_testing import check_dicts


@pytest.mark.parametrize(
    'input_file, levelized_cost',
    [
        ('Thermal/upper_level_files/thermal_three_year_construction_test.md', 3.324088339563744),
        ('PV_E/upper_level_files/pv_e_short_plant_life_test.md', 6.114019372881751),
        ('PEC/upper_level_files/pec_basis_year_test.md', 184.21363879554758),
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


def test_incomplete_construction_spending() -> None:
    '''Construction fractions which do not sum to 100% raise an error.'''

    with pytest.raises(ValueError, match = 'sum to 80.00%'):
        pyH2A(
            'src/tests/end_to_end/Thermal/upper_level_files/thermal_incomplete_construction_test.md',
            'src/tests/end_to_end/',
        )


if __name__ == '__main__':
    test_cash_flow_settings(
        'Thermal/upper_level_files/thermal_three_year_construction_test.md',
        3.324088339563744,
    )
