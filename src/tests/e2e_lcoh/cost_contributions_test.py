from __future__ import annotations

from pyH2A.run_pyH2A import pyH2A
from pyH2A.Utilities.Unit_Handler import Quantity
from tests.Utilities.check_dicts_for_testing import check_dicts


def sum_contributions(table_groups: dict) -> dict:
    '''Sum the individual contributions of each table group.

    Parameters
    ----------
    table_groups : dict
        Contributions of each table group.

    Returns
    -------
    sums : dict
        Sum of the entries in `Data` for each table group.
    '''

    sums = {}

    for table_group, contributions in table_groups.items():
        costs = [cost.unit['USD'] for cost in contributions['Data'].values()]
        sums[table_group] = Quantity(sum(costs), 'USD')

    return sums


def test_contributions_match_cash_flow() -> None:
    '''The cost contributions add up to the costs in the cash flow.

    The model has three construction years, two start-up years, debt
    financing and price levels which differ between the years. Costs which
    are part of the cash flow, but not of a table group (land, labor and
    process water), are set to 0.
    '''

    result = pyH2A(
        'src/tests/end_to_end/PV_E/upper_level_files/pv_e_cost_contributions_test.md',
        'src/tests/end_to_end/',
    )
    inp = result.base_case.inp
    cash_flow = result.base_case.plugs['Discounted_Cash_Flow_Plugin']

    depreciable_capital = (cash_flow.annual_initial_depreciable_capital.sum()
                           + cash_flow.principal_payment.sum())
    cash_flow_totals = {
        'Depreciable capital': Quantity(depreciable_capital, 'USD'),
        'Other Non-Depreciable Capital Cost': Quantity(
            cash_flow.annual_non_depreciable_capital.sum(),
            'USD',
        ),
        'Replacement': Quantity(cash_flow.annual_replacement_costs.sum(), 'USD'),
        'Other Fixed Operating Cost': Quantity(
            cash_flow.annual_fixed_operating_costs.sum(),
            'USD',
        ),
        'Other Variable Operating Cost': Quantity(
            cash_flow.annual_variable_operating_costs.sum(),
            'USD',
        ),
    }

    tolerance = 1e-6
    table_groups = [
        'Direct Capital Cost',
        'Indirect Capital Cost',
        'Other Non-Depreciable Capital Cost',
        'Replacement',
        'Unplanned Replacement',
        'Other Fixed Operating Cost',
        'Other Variable Operating Cost',
    ]
    contributions = {name: inp[name]['Contributions']['Value'] for name in table_groups}
    totals = {name: contributions[name]['Total'] for name in table_groups}
    sums = sum_contributions(contributions)

    depreciable_contributions = (totals['Direct Capital Cost'].unit['USD']
                                 + totals['Indirect Capital Cost'].unit['USD'])
    contribution_totals = {
        'Depreciable capital': Quantity(depreciable_contributions, 'USD'),
        'Other Non-Depreciable Capital Cost': totals['Other Non-Depreciable Capital Cost'],
        'Replacement': totals['Replacement'],
        'Other Fixed Operating Cost': totals['Other Fixed Operating Cost'],
        'Other Variable Operating Cost': totals['Other Variable Operating Cost'],
    }

    check_dicts(contribution_totals, cash_flow_totals, tolerance)
    check_dicts(sums, totals, tolerance)


if __name__ == '__main__':
    test_contributions_match_cash_flow()
