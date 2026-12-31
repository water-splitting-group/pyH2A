from datetime import datetime
from pathlib import Path
import numpy as np
from typing import List
import copy

from pyH2A import __version__
from pyH2A.Discounted_Cash_Flow import Discounted_Cash_Flow
from pyH2A.Utilities.constants import (
    BASE_VALUE_KEYWORDS,
    BASE_VALUE_TOLERANCE,
    FACTOR_TYPE,
    PERCENT_SIGN,
)
from pyH2A.Utilities.IO.input_processing import parse_parameter_to_array, process_cell
from pyH2A.Utilities.input_modification import (parse_parameter, 
												get_by_path, 
												set_by_path,)
from pyH2A.Utilities.output_utilities import dynamic_value_formatting
from pyH2A.Utilities.plugin_input_output_processing import Template_File


def select_non_reference_value(reference, values):
	'''Select value from values which is not the reference one.

	Parameters
	----------
	reference : float
		Reference (base) value.
	values : ndarray
		Value range, which contains `reference` as one of its values.

	Returns
	-------
	float
		First value of `values` which is not equal to `reference` (the limit value).
	'''

	idx = np.invert(np.equal(values, reference))
	return float(values[idx][0])

def read_dependent_variable(dependent_variable_inp : dict,
                            keys : List[str] = ['Path to variable', 'Variable unit']) -> dict:
    '''
    Read the first row of the `Dependent variable` table.

    Parameters
    ----------
    dependent_variable_inp : dict
        Resolved `Dependent variable` table. The row name is the name of the
        dependent variable.
    keys : list of str, optional
        Keys which have to be present in the row. If 'Target range' is
        included, the target range is read as well.

    Returns
    -------
    dict
        Name, path (list of keys), unit and label (used in plots and results
        files) of the dependent variable and, if requested, its target range
        (ndarray of the two bounds in the unit of the dependent variable).

    Raises
    ------
    KeyError
        If one of `keys` is missing in the row.
    ValueError
        If the target range does not consist of two values.

    Examples
    --------
    >>> read_dependent_variable({
    ...     'Levelized cost': {
    ...         'Path to variable': 'Dependent Variables > Levelized cost > Value',
    ...         'Variable unit': 'USD/kg[H2]',
    ...     },
    ... })
    {'Name': 'Levelized cost',
     'Path': ['Dependent Variables', 'Levelized cost', 'Value'],
     'Unit': 'USD/kg[H2]',
     'Label': 'Levelized cost / USD/kg[H2]'}
    '''

    name = list(dependent_variable_inp)[0]
    dependent_variable = dependent_variable_inp[name]

    # Check that all keys are in the dependent_variable_inp dictionary
    for key in keys:
        if key not in dependent_variable:
            raise KeyError(f"Key '{key}' not found in dependent_variable_inp dictionary.")


    path = parse_parameter(dependent_variable['Path to variable'], delimiter = '>')

    unit = dependent_variable['Variable unit']

    dependent_variable_dict = {'Name': name,
                               'Path': path,
                               'Unit': unit,
                               'Label': f'{name} / {unit}',}

    if 'Target range' in keys:
        target_range = parse_parameter_to_array(dependent_variable['Target range'],
                                                delimiter = ';')

        if len(target_range) != 2:
            raise ValueError(
                f"'Dependent variable > {name} > Target range' has to contain two values, "
                f"but is '{dependent_variable['Target range']}'."
            )

        dependent_variable_dict['Target range'] = target_range

    return dependent_variable_dict

def process_parameters(parameters_inp : dict,
                       whole_inp : dict,
                       keys = ['Parameter path', 'Values']) -> dict:
    '''
    Read the parameters which are varied by an analysis module.

    Parameters
    ----------
    parameters_inp : dict
        Resolved parameters table of an analysis module (e.g. `Parameters -
        Monte_Carlo_Analysis`). Each row name is the display name of a
        parameter.
    whole_inp : dict
        Complete input dictionary, used to retrieve the base values of the
        parameters.
    keys : list of str, optional
        Keys which have to be present in the rows. If 'Type' is included, it
        is stored as well.

    Returns
    -------
    dict
        One entry per parameter with its path ('Parameter'), sorted value
        range ('Values'), reference value ('Reference'), the value of the
        range which is not the reference ('Limit'), whether a value is
        specified in percent ('Percent'), column in the array of parameter
        values ('Index'), position in the table ('Input Index') and, if
        requested, 'Type'.

    Raises
    ------
    KeyError
        If one of `keys` is missing in the rows.
    ValueError
        If an entry of a value range is neither a number nor a permitted
        reference to the base value, if a value range does not consist of
        two different values, or if two rows have the same `Parameter path`.

    Notes
    -----
    `Values` contains entries separated by ';'. Each entry is a number, or
    `Base` or `Reference` to use the base value from `whole_inp`.

    Base values are retrieved from a copy of `whole_inp`, since resolving
    paths in a cell (e.g. "{Table > Entry > Bottom Key, unit} * 2") modifies
    the dictionary.

    Parameters of type 'factor' are multiplied with their base value, so
    their reference is a factor of 1. `Base` and `Reference` cannot be used
    for them, e.g. use "1; 1.5" instead.

    Examples
    --------
    >>> process_parameters(
    ...     {
    ...         'PV efficiency': {
    ...             'Parameter path': 'Photovoltaic > Efficiency > Value',
    ...             'Values': 'Base; 0.3',
    ...         },
    ...     },
    ...     {'Photovoltaic': {'Efficiency': {'Value': 0.2}}},
    ... )
    {'PV efficiency': {'Parameter': ['Photovoltaic', 'Efficiency', 'Value'],
                       'Values': array([0.2, 0.3]),
                       'Reference': 0.2,
                       'Limit': 0.3,
                       'Percent': False,
                       'Index': 0,
                       'Input Index': 0}}
    '''

    # Check that all keys are in the parameters_inp dictionary
    for key in keys:
        if key not in parameters_inp[list(parameters_inp)[0]]:
            raise KeyError(f"Key '{key}' not found in parameters_inp dictionary.")

    parameters = {}

    for counter, key in enumerate(parameters_inp):
        path = parse_parameter(parameters_inp[key]['Parameter path'], delimiter = '>')

        for name, parameter in parameters.items():
            if parameter['Parameter'] == path:
                raise ValueError(
                    f"'{name}' and '{key}' are the same parameter "
                    f"('{parameters_inp[key]['Parameter path']}'), which can only be listed once."
                )

        base_inp = copy.deepcopy(whole_inp)

        # Factors are multiplied with the base value, so that a factor
        # of 1 corresponds to the base value.
        if parameters_inp[key].get('Type') == FACTOR_TYPE:
            reference = 1.
            special_values = []
        else:
            reference = process_cell(base_inp, *path)
            special_values = BASE_VALUE_KEYWORDS

        values_range = parse_parameter_to_array(parameters_inp[key]['Values'],
                                                delimiter = ';',
                                                path = path,
                                                dictionary = base_inp,
                                                special_values = special_values)

        # A value can differ from the base value by a rounding error, e.g.
        # if only one of them is specified in percent.
        is_reference = np.isclose(values_range, reference, rtol = BASE_VALUE_TOLERANCE, atol = 0)
        values_range[is_reference] = reference
        values_range = values_range[np.argsort(values_range)]

        if len(values_range) != 2 or values_range[0] == values_range[1]:
            raise ValueError(
                f"'Values' of parameter '{key}' has to contain two different values, "
                f"but '{parameters_inp[key]['Values']}' corresponds to {values_range}."
            )

        limit = select_non_reference_value(reference, values_range)
    
        parameters[key] = {'Parameter': path, 
                           'Values': values_range, 
                           'Reference': reference, 
                           'Limit': limit,
                           'Percent': PERCENT_SIGN in str(parameters_inp[key]['Values']),
                           'Index': counter, 
                           'Input Index': counter,}

        if 'Type' in keys:
            parameters[key]['Type'] = parameters_inp[key]['Type']
        
    return parameters

def format_parameter_value(value,
                           parameter,
                           cutoff = 7):
    '''Format a parameter value for display in plots.

    Used by all analysis modules, so that values are shown in the same
    way as they are specified in the input file.

    Parameters
    ----------
    value : float
        Parameter value.
    parameter : dict
        Entry of the dictionary returned by `process_parameters()`.
    cutoff : int, optional
        Length of number string at which it is converted to
        scientific/millified representation.

    Returns
    -------
    str
        Formatted value: as percentage if the value range of the
        parameter is specified in percent, and with an "x" for factors.

    Examples
    --------
    >>> format_parameter_value(0.4, {'Percent': True, 'Type': 'value'})
    '40%'
    >>> format_parameter_value(1.5, {'Percent': False, 'Type': 'factor'})
    '1.5x'
    '''

    if parameter['Percent']:
        # Rounding removes floating point errors, e.g. 28.000000000000004.
        percentage = round(float(value) * 100, 10)
        return f'{dynamic_value_formatting(percentage, cutoff = cutoff)}{PERCENT_SIGN}'

    formatted_value = dynamic_value_formatting(float(value), cutoff = cutoff)

    if parameter.get('Type') == FACTOR_TYPE:
        return f'{formatted_value}x'

    return formatted_value

def substitute_parameters(parameters,
                          values,
                          whole_inp):
    '''Substitute parameter values in a copy of the input dictionary.

    Parameters
    ----------
    parameters : dict
        Parameters, as returned by `process_parameters()`.
    values : ndarray
        Parameter values (the position of each parameter is given by its
        'Index').
    whole_inp : dict
        Input dictionary of the model. It is not modified.

    Returns
    -------
    input_dict : dict
        Copy of the input dictionary with the parameter values.

    Examples
    --------
    >>> substitute_parameters(
    ...     {'PV efficiency': {
    ...         'Parameter': ['Photovoltaic', 'Efficiency', 'Value'],
    ...         'Index': 0,
    ...     }},
    ...     np.array([0.3]),
    ...     {'Photovoltaic': {'Efficiency': {'Value': 0.2}}},
    ... )
    {'Photovoltaic': {'Efficiency': {'Value': 0.3}}}
    '''

    input_dict = copy.deepcopy(whole_inp)

    for parameter in parameters.values():
        set_by_path(
            input_dict,
            parameter['Parameter'],
            values[parameter['Index']],
            value_type = parameter.get('Type', 'value'),
        )

    return input_dict

def substitute_parameters_and_run(parameters : dict,
                                  values : np.ndarray,
                                  whole_inp : dict,
                                  dependent_variable : dict) -> float:
    '''
    Substitute the parameters in the input dictionary with the given values and run the calculation.

    Parameters
    ----------
    parameters : dict
        Dictionary containing the parameter information.
    values : np.ndarray
        Array of parameter values to be substituted.
    whole_inp : dict
        The original input dictionary.
    dependent_variable : dict
        Dictionary containing the path and unit of the dependent variable.

    Returns
    -------
    float
        The result of the calculation.
    '''

    input_dict = substitute_parameters(parameters, values, whole_inp)
    # Unprocessed inputs are only reported for the base case, since the
    # warnings would otherwise be repeated for every evaluation.
    dcf = Discounted_Cash_Flow(input_dict, print_info = False, check_processing = False)

    result = get_by_path(dcf.inp, dependent_variable['Path']) # Retrieve the dependent variable from the dcf object
    result = result.unit[dependent_variable['Unit']] # Convert result to unit of dependent variable

    return result


def check_output_file(table: str,
                      settings: dict) -> None:
    '''Check that the folder of the output file of an analysis module exists.

    It is called before the model is evaluated, so that a wrong path does
    not cause the loss of the results after a long run.

    Parameters
    ----------
    table : str
        Name of the table with the settings of the analysis module.
    settings : dict
        Resolved table with the settings, in which `Output File` is optional.

    Raises
    ------
    FileNotFoundError
        If the folder does not exist.
    '''

    if 'Output File' not in settings:
        return

    file_name = settings['Output File']['Value']

    if not Path(file_name).parent.is_dir():
        raise FileNotFoundError(
            f"The folder of '{table} > Output File > Value' ('{file_name}') does not exist."
        )

def save_results_tables(file_name,
                        tables,
                        input_file):
    '''Save the results of an analysis module as Markdown tables.

    Parameters
    ----------
    file_name : str
        Path to the results file.
    tables : dict
        Tables, in the nested structure of a pyH2A input dictionary
        (table > row > column).
    input_file : str
        Path to the input file of the analysis.

    Notes
    -----
    A `Metadata` table with the input file, the time of saving and the
    pyH2A version is added. The file has the format of a pyH2A input
    file, so that it can be read with `convert_input_to_dictionary()`.

    Examples
    --------
    >>> save_results_tables(
    ...     'results.md',
    ...     {'Optimized parameters': {'PV power / MW': {'Optimal value': 1360.0}}},
    ...     'input.md',
    ... )

    Content of `results.md`:

    # Optimized parameters

    Parameter | Optimal value
    --- | ---
    PV power / MW | 1360.0

    # Metadata

    Parameter | Value
    --- | ---
    Input file | input.md
    Timestamp | 2026-01-01T12:00:00+01:00
    pyH2A version | 0.0a1
    '''

    current_time = datetime.now().astimezone()
    metadata = {
        'Input file': {'Value': input_file},
        'Timestamp': {'Value': current_time.isoformat(timespec = 'seconds')},
        'pyH2A version': {'Value': __version__},
    }

    Template_File({**tables, 'Metadata': metadata}).write_template_file(file_name)
