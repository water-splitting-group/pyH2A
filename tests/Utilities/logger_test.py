from __future__ import annotations

import logging
import pickle
from pathlib import Path

import pytest

from pyH2A.Plugins import Discounted_Cash_Flow_Plugin
from pyH2A.run_pyH2A import pyH2A
from pyH2A.Utilities.IO.output_file import load_output
from pyH2A.Utilities.logger import (
    collect_warnings,
    log_warnings,
    record_log,
    summarize_warnings,
)

INPUT = '''# Input files to merge

Name | Value
--- | ---
Base | tests/end_to_end/PV_E_Base_test.md
Default TEA | pyH2A.Config~Defaults_TEA.md

# Photovoltaic

Name | Value | Unit
--- | --- | ---
Eficiency | 25% | -

# Dependent variable

Name | Path to variable | Variable unit | Target range
--- | --- | --- | ---
LCOH | Dependent Variables > Levelized cost > Value | USD/kg[H2] | 0; 10

# Sensitivity_Analysis

Name | Value
--- | ---

# Parameters - Sensitivity_Analysis

Name | Parameter path | Type | Values
--- | --- | --- | ---
Power loss | Photovoltaic > Power loss per year > Value | value | 0.1%; 1%
'''


def test_log_of_run(tmp_path: Path,
                    monkeypatch: pytest.MonkeyPatch,
                    capsys: pytest.CaptureFixture[str]) -> None:
    '''Warnings are printed and stored, and evaluations are summarized.

    Without a tolerance, the rounding errors of the NPV cause a warning in
    every evaluation of the model: once for the base case and three times
    for the sensitivity analysis (base, lower and upper value).
    '''

    unused_input = 'Photovoltaic > Eficiency > Value'
    ground_truth = [
        ('Discounted_Cash_Flow_Plugin', None, None),
        ('input_processing', unused_input, None),
        ('Discounted_Cash_Flow_Plugin', None, 3),
    ]
    monkeypatch.setattr(Discounted_Cash_Flow_Plugin, 'NPV_TOLERANCE', -1)
    input_file = tmp_path / 'Warnings.md'
    input_file.write_text(INPUT)

    result = pyH2A(str(input_file), str(tmp_path))
    output = load_output(str(tmp_path / 'Warnings_output.json'))
    printed_lines = capsys.readouterr().out.splitlines()

    warnings = [
        (entry['source'], entry.get('location'), entry.get('count'))
        for entry in output['warnings']
    ]
    printed_warnings = [line for line in printed_lines if line.startswith('Warning: ')]
    finished_plugins = [
        entry['message'].split()[0]
        for entry in output['log']
        if ' finished in ' in entry['message']
    ]

    assert warnings == ground_truth
    assert finished_plugins == list(result.base_case.plugs)
    assert len(printed_warnings) == 3
    assert printed_warnings[1] == f'Warning: "{unused_input}" has not been processed'
    assert printed_warnings[2].endswith('(3 times)')


def test_warnings_of_worker_processes() -> None:
    '''Warnings returned by worker processes are added up.'''

    logger = logging.getLogger('pyH2A.Example')
    returned_warnings = []

    for value in (1, 2):
        with collect_warnings() as warnings:
            logger.info('Not collected')
            logger.warning('NPV: %s', value)

        returned_warnings.append(pickle.loads(pickle.dumps(warnings)))

    with record_log(show_details = False) as entries:
        log_warnings(returned_warnings)

    assert [(entry['message'], entry['count']) for entry in entries] == [('NPV: 1', 2)]


def test_detailed_log(tmp_path: Path,
                      capsys: pytest.CaptureFixture[str]) -> None:
    '''Inserted values are only shown if detailed information is requested.'''

    message = "'Power Generation' is being created by"
    input_file = 'tests/end_to_end/PV_E_Base_test.md'

    brief_result = pyH2A(input_file, str(tmp_path))
    brief_output = capsys.readouterr().out
    detailed_result = pyH2A(input_file, str(tmp_path), print_info = True)
    detailed_output = capsys.readouterr().out

    assert message not in brief_output
    assert message in detailed_output
    assert not any(message in entry['message'] for entry in brief_result.log)
    assert any(message in entry['message'] for entry in detailed_result.log)


def test_summary_is_logged_after_an_error() -> None:
    '''Warnings with different values are counted, also if an error follows.'''

    logger = logging.getLogger('pyH2A.Example')

    with record_log(show_details = False) as entries:
        with pytest.raises(ValueError):
            with summarize_warnings():
                logger.warning('NPV: %s', 1)
                logger.warning('NPV: %s', 2)
                raise ValueError

    assert [(entry['message'], entry['count']) for entry in entries] == [('NPV: 1', 2)]
