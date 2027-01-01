from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest

from pyH2A.Analysis.Comparative_MC_Analysis import Comparative_MC_Analysis
from pyH2A.Analysis.Monte_Carlo_Analysis import Monte_Carlo_Analysis
from pyH2A.run_pyH2A import pyH2A
from pyH2A.Utilities.Analysis_Utilities.analysis_utilities import substitute_parameters_and_run
from pyH2A.Utilities.input_modification import convert_input_to_dictionary
from tests.Utilities.check_dicts_for_testing import check_dicts

INPUT_DIRECTORY = 'src/tests/Analysis/Comparative_MC'


def test_comparative_mc(tmp_path: Path) -> None:
    '''End-to-end test of the comparison of two PV+E models.

    The second model has a larger PV capacity and a battery, whose cost is
    an additional Monte Carlo parameter. The saved Monte Carlo results of
    both models are read.

    The ground truth was calculated from the saved results without using
    the analysis modules.
    '''

    ground_truth = {
        'Dependent variable': 'Levelized cost / USD/kg[H2]',
        'Target range': np.array([1.5, 1.6]),
        'PV + E': {
            'Color': 'darkblue',
            'Samples': 2000,
            'Parameters': 4,
            'Samples in target range': 140,
            'Mean development distance': 0.6087538346194283,
        },
        'PV + E + Battery': {
            'Color': 'darkred',
            'Samples': 2000,
            'Parameters': 5,
            'Samples in target range': 83,
            'Mean development distance': 0.6490314001711264,
        },
    }
    ground_truth_images = {'PV + E': 'pyH2A.Other~PV_E_Clipart.png'}
    ground_truth_figures = {
        'Monte_Carlo_Comparative_Distance_Histogram_Comparative_MC_Test.png',
        'Monte_Carlo_Comparative_Distance_Response_Relationship_Comparative_MC_Test.png',
        'Monte_Carlo_Combined_Plot_Comparative_MC_Test.png',
    }

    result = pyH2A(f'{INPUT_DIRECTORY}/Comparative_MC_Test.md', str(tmp_path))
    comparison = result.meta_modules['Comparative_MC_Analysis']['Module']

    values = {
        'Dependent variable': comparison.dependent_variable['Label'],
        'Target range': comparison.target_range,
    }
    images = {}

    for name, entry in comparison.models.items():
        monte_carlo = entry['Model']
        values[name] = {
            'Color': monte_carlo.color,
            'Samples': len(monte_carlo.results),
            'Parameters': len(monte_carlo.parameters),
            'Samples in target range': len(monte_carlo.target_range_data),
            'Mean development distance': np.mean(monte_carlo.distances),
        }

        if 'Image' in entry:
            images[name] = entry['Image']

    figures = {path.name for path in tmp_path.iterdir()}

    check_dicts(values, ground_truth)
    check_dicts(images, ground_truth_images)
    assert figures == ground_truth_figures


@pytest.mark.parametrize(
    'file_name',
    ['PV_E_Monte_Carlo.md', 'PV_E_Battery_Monte_Carlo.md'],
)
def test_saved_results(file_name: str) -> None:
    '''The saved Monte Carlo results agree with the current models.'''

    input_file = f'{INPUT_DIRECTORY}/{file_name}'
    inp = convert_input_to_dictionary(input_file)
    monte_carlo = Monte_Carlo_Analysis(input_file)
    samples = monte_carlo.results[:3]

    response = [
        substitute_parameters_and_run(
            monte_carlo.parameters,
            sample[:-1],
            inp,
            monte_carlo.dependent_variable,
        )
        for sample in samples
    ]

    check_dicts({'Response': np.array(response)}, {'Response': samples[:, -1]})


@pytest.mark.parametrize(
    'attribute, changed_value, message',
    [
        ('target_range', np.array([1.5, 1.7]), 'target range'),
        ('dependent_variable', {'Label': 'Global warming'}, 'dependent variable'),
    ],
)
def test_inconsistent_models(attribute: str,
                             changed_value: np.ndarray | dict,
                             message: str) -> None:
    '''Models with different dependent variables or target ranges are rejected.'''

    comparison = Comparative_MC_Analysis(f'{INPUT_DIRECTORY}/Comparative_MC_Test.md')
    setattr(comparison.models['PV + E + Battery']['Model'], attribute, changed_value)

    with pytest.raises(ValueError, match = message):
        comparison.check_consistency()


def test_display_parameters(tmp_path: Path,
                            capsys: pytest.CaptureFixture[str]) -> None:
    '''Misspelled display parameters are reported, and numbers are rejected.'''

    warning = 'Warning: "Display Parameters > Colour > Value" has not been processed'
    original_text = Path(f'{INPUT_DIRECTORY}/PV_E_Battery_Monte_Carlo.md').read_text()
    misspelled_file = tmp_path / 'misspelled.md'
    misspelled_file.write_text(original_text.replace('Color | darkred', 'Colour | darkred'))
    number_file = tmp_path / 'number.md'
    number_file.write_text(original_text.replace('Color | darkred', 'Color | 5'))

    Monte_Carlo_Analysis(str(misspelled_file))

    assert warning in capsys.readouterr().out
    with pytest.raises(TypeError, match = 'Display Parameters > Color > Value'):
        Monte_Carlo_Analysis(str(number_file))


def test_unused_inputs(tmp_path: Path,
                       capsys: pytest.CaptureFixture[str]) -> None:
    '''Unused inputs in the file of a compared model are reported once.'''

    ground_truth = {'Warning: "Unused table > Entry > Value" has not been processed': 1}

    model_text = Path(f'{INPUT_DIRECTORY}/PV_E_Monte_Carlo.md').read_text()
    model_file = tmp_path / 'model.md'
    model_file.write_text(f'''{model_text}

# Unused table

Name | Value | Unit
--- | --- | ---
Entry | 2 | -
''')
    comparison_text = Path(f'{INPUT_DIRECTORY}/Comparative_MC_Test.md').read_text()
    input_file = tmp_path / 'input.md'
    input_file.write_text(
        comparison_text.replace(f'{INPUT_DIRECTORY}/PV_E_Monte_Carlo.md', str(model_file))
    )

    pyH2A(str(input_file), str(tmp_path))
    output = capsys.readouterr().out

    check_dicts({warning: output.count(warning) for warning in ground_truth}, ground_truth)


if __name__ == '__main__':
    pyH2A('src/tests/Analysis/Comparative_MC/Comparative_MC_Test.md', '.')
