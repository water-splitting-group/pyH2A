from __future__ import annotations

from pathlib import Path

import pytest
from matplotlib.figure import Figure

from pyH2A.Analysis.Contribution_Analysis import Contribution_Analysis
from pyH2A.run_pyH2A import pyH2A
from tests.Utilities.check_dicts_for_testing import check_dicts


def read_contribution_plot(figure: Figure) -> dict:
    '''Read the axis label, bars and bar labels of a contribution plot.

    Parameters
    ----------
    figure : matplotlib.figure.Figure
        Contribution plot.

    Returns
    -------
    dict
        Label of the x axis ('Label'), length of each bar ('Bars') and
        the values written next to the bars ('Shown values'), from bottom
        to top.
    '''

    axes = figure.axes[0]
    names = [label.get_text() for label in axes.get_yticklabels()]
    lengths = [float(bar.get_width()) for bar in axes.patches]

    return {
        'Label': axes.get_xlabel(),
        'Bars': dict(zip(names, lengths)),
        'Shown values': [text.get_text() for text in axes.texts],
    }


@pytest.mark.parametrize(
    'file_name, ground_truth',
    [
        (
            'Levelized_Cost_Test',
            {
                'Label': 'Levelized cost / USD/kg[H2]',
                'Bars': {
                    'Salvage': -0.0684902353841111,
                    'Non depreciable capital': 0.0015783716289250363,
                    'Variable operating costs': 0.006,
                    'Working capital reserve': 0.009904688422215148,
                    'Decommissioning': 0.06845637170375078,
                    'Taxes': 0.08433570729892916,
                    'Replacement costs': 0.1871301576501541,
                    'Principal payment': 0.2818911538961121,
                    'Interest': 0.6717498591375083,
                    'Fixed operating costs': 0.733073490230915,
                    'Initial equity depreciable capital': 1.2762888589384027,
                    '$\\bf{Total}$ ': 3.2519184235228007,
                },
                'Shown values': [
                    '-0.0685', '0.00158', '0.006', '0.0099', '0.0685', '0.0843',
                    '0.187', '0.282', '0.672', '0.733', '1.28', '3.25',
                ],
            },
        ),
        (
            'Direct_Capital_Costs_Test',
            {
                'Label': 'Direct capital costs / USD',
                'Bars': {
                    'Battery': 0.0,
                    'Reverse Osmosis': 3932316.4212535196,
                    'Electrolyzer': 431200000.0,
                    'PV': 826180000.0,
                    '$\\bf{Total}$ ': 1261312316.4212537,
                },
                'Shown values': ['0', '3.93M', '431.20M', '826.18M', '1.26B'],
            },
        ),
        (
            'Replacement_Costs_Test',
            {
                'Label': 'Replacement costs / USD',
                'Bars': {
                    'Unplanned Replacement': 0.0,
                    'Electrolyzer stack replacement': 172480000.0,
                    '$\\bf{Total}$ ': 172480000.0,
                },
                'Shown values': ['0', '172.48M', '172.48M'],
            },
        ),
        (
            'Global_Warming_Potential_Test',
            {
                'Label': 'Global warming potential (GWP100) / kg[$CO_{2}$-Eq]/kg[H2]',
                'Bars': {
                    'Direct impacts': 0.0,
                    'Number of reverse osmosis units': 0.0007307479202331706,
                    'Electrolysis stacks (lifetime)': 0.039252477543827354,
                    'Electrolysis BOP (installed once)': 0.1118775518170346,
                    'Battery lifetime mass': 0.5887144413815313,
                    'PV Modules (by area)': 1.3002475758770404,
                    '$\\bf{Total}$ ': 2.0408227945396686,
                },
                'Shown values': ['0', '0.000731', '0.0393', '0.112', '0.589', '1.3', '2.04'],
            },
        ),
        (
            'Yearly_Costs_Test',
            {
                'Label': 'Other variable operating costs / USD',
                'Bars': {
                    'Grid Electricity': 0.0,
                    'Monitoring': 4000.0,
                    'Cleaning': 30000.0,
                    '$\\bf{Total}$ ': 34000.0,
                },
                'Shown values': ['0', '4.00K', '30.00K', '34.00K'],
            },
        ),
    ],
    ids = [
        'Levelized cost',
        'Summed table group',
        'Replacement costs',
        'Life cycle impact',
        'Yearly costs without LCA',
    ],
)
def test_contributions(file_name: str,
                       ground_truth: dict,
                       tmp_path: Path) -> None:
    '''End-to-end test of the cost and LCA breakdowns of the PV+E model.

    Capital, replacement and yearly costs follow from the specific costs
    and capacities in the input file. Yearly costs are summed over the 20
    years of operation. The contributions to the global warming potential
    were calculated without `Contribution_Analysis`: each one is the
    decrease of the impact if the amount of the component is set to 0.
    The totals of the levelized cost and the global warming potential are
    the results of the end-to-end tests of the model.
    '''

    result = pyH2A(
        f'src/tests/Analysis/Contribution_Analysis/{file_name}.md',
        str(tmp_path),
    )
    figure = result.meta_modules['Contribution_Analysis']['Contribution plot']
    saved_figures = [path.name for path in tmp_path.iterdir()]

    check_dicts(read_contribution_plot(figure), ground_truth)
    assert saved_figures == [f'Contribution_Plot_{file_name}.png']


def test_several_contributions_are_rejected(tmp_path: Path) -> None:
    '''The `Contribution_Analysis` table is limited to one row.'''

    base_file = Path('src/tests/Analysis/Contribution_Analysis/Replacement_Costs_Test.md')
    first_row = 'Replacement costs | {Replacement > Contributions > Value, USD}\n'
    second_row = 'Capital costs | {Direct Capital Cost > Contributions > Value, USD}\n'

    input_file = tmp_path / 'input.md'
    input_file.write_text(base_file.read_text().replace(first_row, first_row + second_row))

    with pytest.raises(ValueError, match = 'exactly one row'):
        Contribution_Analysis(str(input_file))


if __name__ == '__main__':
    pyH2A(
        'src/tests/Analysis/Contribution_Analysis/Levelized_Cost_Test.md',
        '.',
    )
