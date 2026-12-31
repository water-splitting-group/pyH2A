from __future__ import annotations

from collections.abc import Callable

import numpy as np
import pytest

from pyH2A.Utilities.Unit_Handler import Quantity
from tests.Utilities.check_dicts_for_testing import check_dicts


@pytest.mark.parametrize(
    'convert_value',
    [
        float,
        lambda value: Quantity(value, 'USD'),
        lambda value: np.array([value]),
    ],
    ids = ['Number', 'Quantity', 'Array'],
)
def test_relative_tolerance(convert_value: Callable) -> None:
    '''Rounding differences of large values are accepted, real ones are not.'''

    expected = {'Cost': convert_value(224479827.31539387)}
    rounding_difference = {'Cost': convert_value(224479827.3153939)}
    real_difference = {'Cost': convert_value(224479927.31539387)}

    check_dicts(rounding_difference, expected)

    with pytest.raises(AssertionError, match = 'mismatch'):
        check_dicts(real_difference, expected)
