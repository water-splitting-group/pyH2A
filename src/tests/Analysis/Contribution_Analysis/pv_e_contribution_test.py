from __future__ import annotations

from pathlib import Path

from matplotlib.figure import Figure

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


def test_pv_e_contributions(tmp_path: Path) -> None:
    '''End-to-end test of the cost and LCA breakdowns of the PV+E model.

    Capital and replacement costs follow from the specific costs and
    capacities in the input file. The contributions to the global warming
    potential were calculated without `Contribution_Analysis`: each one is
    the decrease of the impact if the amount of the component is set to 0.
    The totals are the results of the end-to-end tests of the model.
    '''

    ground_truth_levelized_cost = {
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
    }
    ground_truth_capital_costs = {
        'Label': 'Direct capital costs / USD',
        'Bars': {
            'Battery': 0.0,
            'Reverse Osmosis': 3932316.4212535196,
            'Electrolyzer': 431200000.0,
            'PV': 826180000.0,
            '$\\bf{Total}$ ': 1261312316.4212537,
        },
        'Shown values': ['0', '3.93M', '431.20M', '826.18M', '1.26B'],
    }
    ground_truth_replacement_costs = {
        'Label': 'Replacement costs / USD',
        'Bars': {
            'Unplanned Replacement': 0.0,
            'Electrolyzer stack replacement': 172480000.0,
            '$\\bf{Total}$ ': 172480000.0,
        },
        'Shown values': ['0', '172.48M', '172.48M'],
    }
    ground_truth_global_warming_potential = {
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
    }
    ground_truth_figures = [
        'Contribution_Plot_Direct_capital_costs_PV_E_Contribution_Test.png',
        'Contribution_Plot_Global_warming_potential_GWP100_PV_E_Contribution_Test.png',
        'Contribution_Plot_Levelized_cost_PV_E_Contribution_Test.png',
        'Contribution_Plot_Replacement_costs_PV_E_Contribution_Test.png',
    ]

    result = pyH2A(
        'src/tests/Analysis/Contribution_Analysis/PV_E_Contribution_Test.md',
        str(tmp_path),
    )
    figures = result.meta_modules['Contribution_Analysis']['Contribution plot']
    levelized_cost = read_contribution_plot(figures['Levelized cost'])
    capital_costs = read_contribution_plot(figures['Direct capital costs'])
    replacement_costs = read_contribution_plot(figures['Replacement costs'])
    global_warming_potential = read_contribution_plot(figures['Global warming potential (GWP100)'])
    saved_figures = sorted(path.name for path in tmp_path.iterdir())

    check_dicts(levelized_cost, ground_truth_levelized_cost)
    check_dicts(capital_costs, ground_truth_capital_costs)
    check_dicts(replacement_costs, ground_truth_replacement_costs)
    check_dicts(global_warming_potential, ground_truth_global_warming_potential)
    assert saved_figures == ground_truth_figures


def test_pv_e_yearly_contributions(tmp_path: Path) -> None:
    '''End-to-end test of the breakdown of yearly costs without LCA.

    The costs are specified per year and summed over the 20 years of
    operation. Grid electricity is an array with one value per year, the
    others are single numbers.
    '''

    ground_truth = {
        'Label': 'Other variable operating costs / USD',
        'Bars': {
            'Grid Electricity': 0.0,
            'Monitoring': 4000.0,
            'Cleaning': 30000.0,
            '$\\bf{Total}$ ': 34000.0,
        },
        'Shown values': ['0', '4.00K', '30.00K', '34.00K'],
    }

    result = pyH2A(
        'src/tests/Analysis/Contribution_Analysis/PV_E_Yearly_Contribution_Test.md',
        str(tmp_path),
    )
    figures = result.meta_modules['Contribution_Analysis']['Contribution plot']
    variable_costs = read_contribution_plot(figures['Other variable operating costs'])

    check_dicts(variable_costs, ground_truth)


if __name__ == '__main__':
    pyH2A(
        'src/tests/Analysis/Contribution_Analysis/PV_E_Contribution_Test.md',
        '.',
    )
    pyH2A(
        'src/tests/Analysis/Contribution_Analysis/PV_E_Yearly_Contribution_Test.md',
        '.',
    )
