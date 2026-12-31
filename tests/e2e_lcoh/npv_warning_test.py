from pathlib import Path

import pytest

from pyH2A.run_pyH2A import pyH2A


def test_npv_warning(tmp_path: Path,
                     capsys: pytest.CaptureFixture[str]) -> None:
    '''The NPV warning is only printed for errors in the cash flow.

    The plant is so large that the rounding errors of the NPV exceed
    1e-6 USD, which is not an error.
    '''

    warning = 'Warning: NPV of After tax post-depreciation cash flow is not 0'

    result = pyH2A(
        'src/tests/end_to_end/PV_E/upper_level_files/pv_e_large_plant_test.md',
        str(tmp_path),
    )
    output_correct = capsys.readouterr().out

    # Taxes which do not match the levelized cost cause an actual error.
    plugin = result.base_case.plugs['Discounted_Cash_Flow_Plugin']
    plugin.annual_taxes = plugin.annual_taxes * 1.0001
    plugin.calculate_cash_flow()
    output_error = capsys.readouterr().out

    assert warning not in output_correct
    assert warning in output_error


if __name__ == '__main__':
    pytest.main([__file__])
