'''Output file of a pyH2A run.'''

from __future__ import annotations

import hashlib
import json
import platform
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import TYPE_CHECKING

import numpy as np

from pyH2A import __version__
from pyH2A.Config.constants import ARRAY_FILE_SUFFIX, OUTPUT_FILE_SUFFIX, OUTPUT_VERSION
from pyH2A.Utilities.input_modification import file_import
from pyH2A.Utilities.IO.output_serializer import deserialize, serialize

if TYPE_CHECKING:
    from pyH2A.Discounted_Cash_Flow import Discounted_Cash_Flow


def build_output(input_file: str,
                 start: datetime,
                 inp: dict,
                 base_case: Discounted_Cash_Flow | None,
                 meta_modules: dict,
                 log: list[dict],
                 error: Exception | None) -> tuple[dict, dict[str, np.ndarray]]:
    '''Collect the content of the output file.

    Parameters
    ----------
    input_file : str
        Path to the input file.
    start : datetime
        Time at which the run started.
    inp : dict
        `dcf.inp` of the base case.
    base_case : Discounted_Cash_Flow or None
        Base case, or None if its calculation failed.
    meta_modules : dict
        Analysis modules which completed.
    log : list of dict
        Messages which were logged during the run.
    error : Exception or None
        Error which stopped the run, if any.

    Returns
    -------
    output : dict
        Content of the JSON file, with the long `inp` at its end.
    arrays : dict
        Large arrays, with their location as key.
    '''

    arrays = {}
    analysis = {
        name: entries['Module'].get_output()
        for name, entries in meta_modules.items()
    }
    serialized_analysis = serialize(analysis, 'analysis', arrays)
    serialized_inp = serialize(inp, 'inp', arrays)

    output = {
        'output_version': OUTPUT_VERSION,
        'run': describe_run(input_file, start, inp, base_case, error),
        'results': serialized_inp.get('Dependent Variables', {}),
        'warnings': [entry for entry in log if entry['level'] == 'WARNING'],
        'analysis': serialized_analysis,
        'log': log,
        'inp': serialized_inp,
    }

    return output, arrays


def describe_run(input_file: str,
                 start: datetime,
                 inp: dict,
                 base_case: Discounted_Cash_Flow | None,
                 error: Exception | None) -> dict:
    '''Describe the status, files, versions and plugins of a run.

    Parameters
    ----------
    input_file : str
        Path to the input file.
    start : datetime
        Time at which the run started.
    inp : dict
        `dcf.inp` of the base case.
    base_case : Discounted_Cash_Flow or None
        Base case, or None if its calculation failed.
    error : Exception or None
        Error which stopped the run, if any.

    Returns
    -------
    run : dict
        Description of the run. Plugins are only listed if the base case
        completed.
    '''

    status = 'completed'
    error_description = None
    plugins = []

    if error is not None:
        status = 'failed'
        error_description = {'type': type(error).__name__, 'message': str(error)}

    if base_case is not None:
        plugins = describe_plugins(base_case)

    duration = datetime.now(timezone.utc) - start
    merged_files = [row['Value'] for row in inp.get('Input files to merge', {}).values()]

    return {
        'status': status,
        'error': error_description,
        'start': start.isoformat(timespec = 'seconds'),
        'duration_s': duration.total_seconds(),
        'input_file': input_file,
        'files_read': [
            {'path': path, 'sha256': calculate_checksum(path)}
            for path in [input_file, *merged_files]
        ],
        'versions': {
            'pyH2A': __version__,
            'python': platform.python_version(),
            'numpy': np.__version__,
            'platform': f'{platform.system()}-{platform.machine()}',
        },
        'plugins': plugins,
    }


def describe_plugins(base_case: Discounted_Cash_Flow) -> list[dict]:
    '''Describe the plugins of a model in the order of their execution.

    Parameters
    ----------
    base_case : Discounted_Cash_Flow
        Base case, after it was calculated.

    Returns
    -------
    plugins : list of dict
        Name, position, module, checksum of the module file and run time
        of each plugin.
    '''

    plugins = []

    for name, duration in base_case.plugin_durations.items():
        module_name = type(base_case.plugs[name]).__module__
        module_file = sys.modules[module_name].__file__

        plugins.append({
            'name': name,
            'position': base_case.inp['Workflow'][name]['Position'],
            'module': module_name,
            'sha256': calculate_checksum(module_file),
            'duration_s': duration,
        })

    return plugins


def calculate_checksum(path: str) -> str:
    '''Calculate the SHA-256 checksum of a file.

    Parameters
    ----------
    path : str
        Path to the file, also in the form `package~file_name`.

    Returns
    -------
    str
        Checksum as a hexadecimal number.
    '''

    with file_import(path, mode = 'rb') as file:
        return hashlib.sha256(file.read()).hexdigest()


def write_output(output: dict,
                 arrays: dict[str, np.ndarray],
                 output_directory: str,
                 name: str) -> None:
    '''Write the JSON file and, if there are large arrays, the array file.

    Parameters
    ----------
    output : dict
        Content of the JSON file.
    arrays : dict
        Large arrays, with their location as key.
    output_directory : str
        Path to the output directory. It is created if it does not exist.
    name : str
        Name of the input file without its extension.

    Notes
    -----
    Files of an earlier run with the same name are overwritten.
    '''

    directory = Path(output_directory)
    directory.mkdir(parents = True, exist_ok = True)
    output_path = directory / f'{name}{OUTPUT_FILE_SUFFIX}'
    array_path = directory / f'{name}{ARRAY_FILE_SUFFIX}'

    text = json.dumps(output, indent = 2, ensure_ascii = False, allow_nan = False)
    output_path.write_text(text, encoding = 'utf-8')

    # An array file of an earlier run would not belong to the new JSON file.
    array_path.unlink(missing_ok = True)

    if arrays:
        np.savez_compressed(array_path, **arrays)


def load_output(path: str) -> dict:
    '''Read an output file, including its array file.

    Parameters
    ----------
    path : str
        Path to the JSON file.

    Returns
    -------
    output : dict
        Content of the output file. `output['inp']` is `dcf.inp` of the
        run, with `Quantity` objects and arrays.

    Raises
    ------
    ValueError
        If the file was written in another version of the format.

    Examples
    --------
    >>> output = load_output('PV_E_Base_test_output.json')
    >>> output['results']['Levelized cost']['Value'].unit['USD/kg[H2]']
    4.194302976489665
    '''

    output_path = Path(path)
    output = json.loads(output_path.read_text(encoding = 'utf-8'))

    if output['output_version'] != OUTPUT_VERSION:
        raise ValueError(
            f"'{path}' has output version {output['output_version']}, "
            f"but this version of pyH2A reads version {OUTPUT_VERSION}."
        )

    array_name = output_path.name.replace(OUTPUT_FILE_SUFFIX, ARRAY_FILE_SUFFIX)
    array_path = output_path.with_name(array_name)
    arrays = {}

    if array_path.exists():
        with np.load(array_path) as array_file:
            arrays = dict(array_file)

    return deserialize(output, arrays)
