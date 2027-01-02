from __future__ import annotations

from functools import reduce

from pyH2A.Utilities.Flow import Flow
from pyH2A.Utilities.IO import input_resolver_function, output_inserter_function

MIXER_PREFIX = 'Flow Mixer - '


class Flow_Mixer_Plugin:
    '''Combine all flows listed in each table "Flow Mixer - <name>".'''

    def __init__(self, dcf, print_info: bool, run: bool = True) -> None:
        self.input_dict = {
            MIXER_PREFIX + '<...>': {
                '<...>': {
                    'Value': {'type': {Flow}, 'carrier': 'any'},
                    'Unit': {'dimension': 'flexible'},
                    'optional': False,
                },
            },
        }
        if run:
            self._run(dcf)

    def _run(self, dcf) -> None:
        self.inputs = input_resolver_function(self.input_dict, dcf, 'Flow_Mixer_Plugin')
        self.output_dict = {}

        for table, rows in self.inputs.items():
            flows = [row['Value'] for row in rows.values()]
            setattr(self, table, reduce(lambda first, second: first.combine(second), flows))
            self.output_dict[table] = {
                'Output': {'Value': {'inserted_value': table, 'type': {Flow}}},
            }

        output_inserter_function(self.output_dict, self, dcf, 'Flow_Mixer_Plugin')
