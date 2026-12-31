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


@pytest.mark.filterwarnings('error:.*singular matrix')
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
                    'Reverse Osmosis': 4160744.1277075205,
                    'Electrolyzer': 456248347.20079994,
                    'PV': 874172679.7086198,
                    '$\\bf{Total}$ ': 1334581771.0371275,
                },
                'Shown values': ['0', '4.16M', '456.25M', '874.17M', '1.33B'],
            },
        ),
        (
            'Replacement_Costs_Test',
            {
                'Label': 'Replacement costs / USD',
                'Bars': {
                    'Unplanned Replacement': 0.0,
                    'Electrolyzer stack replacement': 224479827.31539387,
                    '$\\bf{Total}$ ': 224479827.31539387,
                },
                'Shown values': ['0', '224.48M', '224.48M'],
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
            'Electrolysis_Stacks_Inputs_Test',
            {
                'Label': 'GWP100 of electrolysis stacks / kg[$CO_{2}$-Eq]/kg[H2]',
                'Bars': {
                    'Direct impacts': 0.0,
                    'sulfuric acid': 6.216854258958571e-07,
                    'copper, anode': 3.627035114885102e-05,
                    'activated carbon, granular': 3.963476015358264e-05,
                    'tetrafluoroethane, R134a': 0.0003025618517976253,
                    'aluminium, wrought alloy': 0.00048036162061009663,
                    'steel, chromium steel 18/8, hot rolled': 0.0007019820599756393,
                    'platinum': 0.004600066026979384,
                    'titanium': 0.03309097918773624,
                    '$\\bf{Total}$ ': 0.039252477543827354,
                },
                'Shown values': [
                    '0', '6.22e-07', '3.63e-05', '3.96e-05', '0.000303',
                    '0.00048', '0.000702', '0.0046', '0.0331', '0.0393',
                ],
            },
        ),
        (
            'PV_Modules_Inputs_Test',
            {
                'Label': 'GWP100 of PV modules / kg[$CO_{2}$-Eq]/kg[H2]',
                'Bars': {
                    'polyethylene terephthalate, granulate, amorphous': 0.008654987863305813,
                    'waste plastic, mixture': 0.010165017221164401,
                    'glass fibre reinforced plastic, polyamide, injection moulded': (
                        0.01035632988800037
                    ),
                    'tempering, flat glass': 0.011172967964436715,
                    'polyvinylfluoride, film': 0.013524774111201085,
                    'electricity, medium voltage': 0.01703021741889596,
                    'ethylvinylacetate, foil': 0.02361069030866396,
                    'Other inputs': 0.027482274107049568,
                    'solar glass, low-iron': 0.06946701153187312,
                    'aluminium alloy, AlMg3': 0.13118034267148404,
                    'photovoltaic cell, multi-Si wafer': 0.9776029627909668,
                    '$\\bf{Total}$ ': 1.3002475758770404,
                },
                'Shown values': [
                    '0.00865', '0.0102', '0.0104', '0.0112', '0.0135', '0.017',
                    '0.0236', '0.0275', '0.0695', '0.131', '0.978', '1.3',
                ],
            },
        ),
        (
            'Yearly_Costs_Test',
            {
                'Label': 'Other variable operating costs / USD',
                'Bars': {
                    'Grid Electricity': 0.0,
                    'Monitoring': 5133.687576652727,
                    'Cleaning': 38502.65682489545,
                    '$\\bf{Total}$ ': 43636.34440154819,
                },
                'Shown values': ['0', '5.13K', '38.50K', '43.64K'],
            },
        ),
        (
            'Fixed_Costs_Test',
            {
                'Label': 'Other fixed operating costs / USD',
                'Bars': {
                    'Other Fixed Operating Costs': 5737741.943858215,
                    '$\\bf{Total}$ ': 5737741.943858215,
                },
                'Shown values': ['5.74M', '5.74M'],
            },
        ),
    ],
    ids = [
        'Levelized cost',
        'Summed table group',
        'Replacement costs',
        'Life cycle impact',
        'Inputs of an LCA component',
        'Inputs of an LCA component supplied by a market process',
        'Yearly costs without LCA',
        'Yearly costs which are the same in every year',
    ],
)
def test_contributions(file_name: str,
                       ground_truth: dict,
                       tmp_path: Path) -> None:
    '''End-to-end test of the cost and LCA breakdowns of the PV+E model.

    Capital, replacement and yearly costs follow from the specific costs
    and capacities in the input file, and from the yearly inflation of
    1.9 %. Prices are from 2016 and operation starts in 2020. Capital is
    spent in the year before (1.019**3), the stacks are replaced 10 years
    after the start (1.019**14). Yearly costs are summed over 20 years of
    operation. Fixed costs are 1.019**(4 + year) of the input, variable
    costs 1.019**year and 75 % of it in the first year. The contributions
    to the global warming potential were calculated without
    `Contribution_Analysis`: each one is the decrease of the impact if the
    amount of the component is set to 0.
    The contributions of the inputs of the electrolysis stacks are the
    decrease of the impact if the input is removed from their production.
    For the PV modules, the two production processes behind the market
    process were selected by hand, and the impacts of their inputs were
    calculated by solving the technosphere matrix for each input.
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

    input_file = tmp_path / 'input.md'
    input_file.write_text(
        '# Contribution_Analysis\n\n'
        'Name | Path to contributions | Contributions unit\n'
        '--- | --- | ---\n'
        'Capital | Direct Capital Cost > Contributions > Value | USD\n'
        'Replacement | Replacement > Contributions > Value | USD\n'
    )

    with pytest.raises(ValueError, match = 'exactly one row'):
        Contribution_Analysis(str(input_file))


def test_misspelled_column(tmp_path: Path,
                           capsys: pytest.CaptureFixture[str]) -> None:
    '''A misspelled optional column is reported.'''

    warning = (
        'Warning: "Contribution_Analysis > GWP100 of PV modules > LCA Component" '
        'has not been processed'
    )
    original_text = Path(
        'src/tests/Analysis/Contribution_Analysis/PV_Modules_Inputs_Test.md',
    ).read_text()
    input_file = tmp_path / 'input.md'
    input_file.write_text(original_text.replace('| LCA component', '| LCA Component'))

    Contribution_Analysis(str(input_file))

    assert warning in capsys.readouterr().out


def test_unused_inputs(tmp_path: Path,
                       capsys: pytest.CaptureFixture[str]) -> None:
    '''Unused inputs of the model are reported once.'''

    ground_truth = {'Warning: "Unused table > Entry > Value" has not been processed': 1}

    original_text = Path(
        'src/tests/Analysis/Contribution_Analysis/Fixed_Costs_Test.md',
    ).read_text()
    input_file = tmp_path / 'input.md'
    input_file.write_text(f'''{original_text}

# Unused table

Name | Value | Unit
--- | --- | ---
Entry | 2 | -
''')

    pyH2A(str(input_file), str(tmp_path))
    output = capsys.readouterr().out

    check_dicts({warning: output.count(warning) for warning in ground_truth}, ground_truth)


if __name__ == '__main__':
    pyH2A(
        'src/tests/Analysis/Contribution_Analysis/Levelized_Cost_Test.md',
        '.',
    )
