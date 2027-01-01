from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest

from pyH2A.run_pyH2A import pyH2A
from pyH2A.Utilities.IO.output_file import load_output
from tests.Utilities.check_dicts_for_testing import check_dicts

BASE_FILE = 'tests/end_to_end/PV_E_Base_test.md'

ANALYSIS_INPUT = f'''# Input files to merge

Name | Value
--- | ---
Base | {BASE_FILE}
Default TEA | pyH2A.Config~Defaults_TEA.md

# Dependent variable

Name | Path to variable | Variable unit | Target range
--- | --- | --- | ---
LCOH | Dependent Variables > Levelized cost > Value | USD/kg[H2] | {{target_range}}

# Monte_Carlo_Analysis

Name | Value
--- | ---
Samples | 5
Random seed | 1

# Parameters - Monte_Carlo_Analysis

Name | Parameter path | Type | Values
--- | --- | --- | ---
Power loss | Photovoltaic > Power loss per year > Value | value | Base; 1%
Battery capacity | Battery > Design capacity > Value | value | Base; 900
'''


def test_output_of_base_case(tmp_path: Path) -> None:
    '''The output file contains the results and the complete dcf.inp.'''

    files_read = [BASE_FILE, 'pyH2A.Config~Defaults_TEA.md']

    result = pyH2A(BASE_FILE, str(tmp_path / 'new_directory'))
    output = load_output(str(tmp_path / 'new_directory' / 'PV_E_Base_test_output.json'))
    run = output['run']
    dependent_variables = result.base_case.inp['Dependent Variables']

    assert run['status'] == 'completed'
    assert [file['path'] for file in run['files_read']] == files_read
    assert [plugin['name'] for plugin in run['plugins']] == list(result.base_case.plugs)
    check_dicts(output['results'], dependent_variables, tolerance = 0)
    check_dicts(output['inp'], result.base_case.inp, tolerance = 0)


def test_output_of_analysis(tmp_path: Path) -> None:
    '''The output file contains the results of analysis modules.'''

    input_file = tmp_path / 'Analysis.md'
    input_file.write_text(ANALYSIS_INPUT.format(target_range = '0; 10'))

    result = pyH2A(str(input_file), str(tmp_path))
    output = load_output(str(tmp_path / 'Analysis_output.json'))
    ground_truth = {
        'Monte_Carlo_Analysis': {
            'Random seed': 1,
            'Dependent variable': 'LCOH',
            'Unit': 'USD/kg[H2]',
            'Columns': ['Power loss', 'Battery capacity', 'LCOH'],
            'Samples': result.meta_modules['Monte_Carlo_Analysis']['Module'].results,
        },
    }

    check_dicts(output['analysis'], ground_truth, tolerance = 0)


def test_output_of_failed_run(tmp_path: Path) -> None:
    '''A run which fails in an analysis module still writes the base case.'''

    input_file = tmp_path / 'Failed.md'
    input_file.write_text(ANALYSIS_INPUT.format(target_range = '0; 1'))

    with pytest.raises(ValueError, match = 'None of the 5 Monte Carlo samples'):
        pyH2A(str(input_file), str(tmp_path))

    output = load_output(str(tmp_path / 'Failed_output.json'))

    assert output['run']['status'] == 'failed'
    assert output['run']['error']['type'] == 'ValueError'
    assert 'Levelized cost' in output['results']


def test_output_of_failed_plugin(tmp_path: Path) -> None:
    '''If a plugin fails, the output contains the values calculated before.'''

    input_file = tmp_path / 'Failed_Plugin.md'
    input_file.write_text(
        '# Input files to merge\n\nName | Value\n--- | ---\n'
        f'Base | {BASE_FILE}\nDefault TEA | pyH2A.Config~Defaults_TEA.md\n\n'
        '# Battery\n\nName | Value | Unit\n--- | --- | ---\nDesign capacity | text | MWh\n'
    )

    with pytest.raises(TypeError, match = 'Battery > Design capacity > Value'):
        pyH2A(str(input_file), str(tmp_path))

    output = load_output(str(tmp_path / 'Failed_Plugin_output.json'))

    assert output['run']['status'] == 'failed'
    assert output['results'] == {}
    assert output['inp']['Power Generation']


def test_names_with_dots(tmp_path: Path) -> None:
    '''Input files which only differ after a dot have their own output.'''

    text = Path('tests/end_to_end/Thermal_Base_test.md').read_text()

    for version in ('1', '2'):
        input_file = tmp_path / f'Thermal.v{version}.md'
        input_file.write_text(text)
        pyH2A(str(input_file), str(tmp_path))

    output_files = {path.name for path in tmp_path.glob('*_output.json')}

    assert output_files == {'Thermal.v1_output.json', 'Thermal.v2_output.json'}


def test_no_output(tmp_path: Path) -> None:
    '''No files are written if the output is switched off.'''

    pyH2A(BASE_FILE, str(tmp_path), save_output = False)

    assert list(tmp_path.iterdir()) == []


def test_array_file_of_earlier_run_is_removed(tmp_path: Path) -> None:
    '''A run without large arrays leaves no array file of an earlier run.'''

    array_path = tmp_path / 'Thermal_Base_test_output_arrays.npz'
    np.savez(array_path, old = np.zeros(1))

    pyH2A('tests/end_to_end/Thermal_Base_test.md', str(tmp_path))

    assert not array_path.exists()


if __name__ == '__main__':
    pyH2A(BASE_FILE, '.')
