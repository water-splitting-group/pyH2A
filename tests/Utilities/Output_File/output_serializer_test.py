from __future__ import annotations

import json

import numpy as np
import pytest

from pyH2A.Discounted_Cash_Flow import Discounted_Cash_Flow
from pyH2A.Utilities.IO.output_serializer import deserialize, serialize
from pyH2A.Utilities.Unit_Handler import Quantity
from tests.Utilities.check_dicts_for_testing import check_dicts


@pytest.mark.parametrize(
    'input_file',
    [
        'tests/end_to_end/PV_E_Base_test.md',
        'tests/end_to_end/PEC_Base_test.md',
        'tests/end_to_end/Photocatalytic_Base_test.md',
        'tests/end_to_end/Thermal_Base_test.md',
    ],
    ids = ['PV_E', 'PEC', 'Photocatalytic', 'Thermal'],
)
def test_read_back(input_file: str) -> None:
    '''dcf.inp is restored after it was converted to JSON.'''

    inp = Discounted_Cash_Flow(input_file).inp
    arrays = {}

    text = json.dumps(serialize(inp, 'inp', arrays), allow_nan = False)
    restored = deserialize(json.loads(text), arrays)

    check_dicts(restored, inp, tolerance = 0)


def test_special_objects() -> None:
    '''Objects without a JSON type are marked, and large arrays are moved.'''

    large_array = np.arange(200.)
    entry = {
        'Quantity': Quantity(5, 'kWh/kg[H2]'),
        'Set': {'b', 'a'},
        'Years': {0.0: np.float64(1.5)},
        'Array': np.array([1., np.inf]),
        'Large array': Quantity(large_array, 'kW'),
    }
    serialized_ground_truth = {
        'Quantity': {'value': 5, 'unit': 'kWh / kg[H2]'},
        'Set': {'set': ['a', 'b']},
        'Years': {'numeric_keys': {'0.0': 1.5}},
        'Array': {'array': [1., {'non_finite': 'inf'}]},
        'Large array': {
            'value': {
                'array_file': 'inp > Large array',
                'shape': [200],
                'min': 0.,
                'max': 199.,
                'sum': 19900.,
            },
            'unit': 'kW',
        },
    }
    arrays = {}

    serialized = serialize(entry, 'inp', arrays)
    restored = deserialize(serialized, arrays)

    assert serialized == serialized_ground_truth
    check_dicts(arrays, {'inp > Large array': large_array})
    check_dicts(restored, entry)


@pytest.mark.parametrize(
    'entry, error',
    [
        ({'Row': object()}, TypeError),
        ({'Row': {'a': 1, 2: 1}}, TypeError),
        ({'Row': {'value': 1, 'unit': 'kg'}}, ValueError),
    ],
    ids = ['unknown type', 'mixed keys', 'reserved keys'],
)
def test_unsupported_objects(entry: dict,
                             error: type[Exception]) -> None:
    '''Objects which could not be restored raise an error with their location.'''

    with pytest.raises(error, match = 'inp > Row'):
        serialize(entry, 'inp', {})
