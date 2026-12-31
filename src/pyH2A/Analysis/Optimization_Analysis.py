import logging

import numpy as np
from scipy.optimize import differential_evolution

from pyH2A.Utilities.Analysis_Utilities.analysis_utilities import (
    check_output_file,
    read_dependent_variable,
    process_parameters,
    save_results_tables,
    substitute_parameters_and_run,
)
from pyH2A.Config.constants import OPTIMIZATION_SIGNS, OPTIMIZER_SETTINGS
from pyH2A.Utilities.IO import input_resolver_function
from pyH2A.Utilities.input_modification import (
    convert_input_to_dictionary,
    reverse_parameter_to_string,
    Inp_Wrapper,
)
from pyH2A.Utilities.logger import summarize_warnings

logger = logging.getLogger(__name__)


def _evaluate_objective(values,
                        sign,
                        inp,
                        parameters,
                        dependent_variable):
    '''Evaluate the function which is minimized by the optimizer.

    Parameters
    ----------
    values : ndarray
        1D array of parameter values (the position of each parameter is
        given by its 'Index').
    sign : int
        1 to minimize the dependent variable, -1 to maximize it.
    inp : dict
        Input dictionary of the model.
    parameters : dict
        Optimized parameters, as returned by `process_parameters()`.
    dependent_variable : dict
        Dependent variable, as returned by `read_dependent_variable()`.

    Returns
    -------
    float
        Value of the dependent variable multiplied by `sign`.
    '''

    result = substitute_parameters_and_run(parameters, values, inp, dependent_variable)

    return sign * result


class Optimization_Analysis:
    '''Optimization of a pyH2A model.

    Finds the parameter values which minimize or maximize a dependent
    variable, e.g. the levelized cost or a life cycle impact.

    Parameters
    ----------
    Dependent variable > [...] > Path to variable : str
        Path to the dependent variable in the model (top key > middle
        key > bottom key format, e.g. Dependent Variables > Levelized
        cost > Value). The row name is the display name of the dependent
        variable. If several rows are given, the first one is used.
    Dependent variable > [...] > Variable unit : str
        Unit in which the dependent variable is optimized and reported
        (e.g. USD/kg[H2]).
    Optimization_Analysis > Direction > Value : str
        Either 'minimize' or 'maximize'.
    Optimization_Analysis > Population size > Value : int, optional
        Number of candidates per optimized parameter in each iteration
        of the optimizer. A smaller population is faster, but the
        optimum may be missed.
    Optimization_Analysis > Maximum iterations > Value : int, optional
        Number of iterations after which the optimizer stops, even if it
        has not converged.
    Optimization_Analysis > Convergence tolerance > Value : float, optional
        The optimizer stops when the standard deviation of the results
        of all candidates is below this fraction of their mean. A
        smaller tolerance gives a more precise optimum, but takes more
        iterations.
    Optimization_Analysis > Random seed > Value : int, optional
        Seed for the random number generator of the optimizer. With a
        seed, the results are reproducible.
    Optimization_Analysis > Output File > Value : str, optional
        Path to the text file in which the results are saved.
    Parameters - Optimization_Analysis > [...] > Parameter path : str
        Path to parameter in input file (top key > middle key > bottom
        key format, without braces and unit, e.g. Photovoltaic > Nominal
        power > Value). The row name is the display name of the
        parameter.
    Parameters - Optimization_Analysis > [...] > Values : str
        Bounds of the parameter, in the format value A; value B (order
        is irrelevant), e.g. '500; 3000'. 'Base' or 'Reference' can be
        used for the base value of the parameter.

    Attributes
    ----------
    dependent_variable : dict
        Dependent variable, see
        :func:`~pyH2A.Utilities.Analysis_Utilities.analysis_utilities.read_dependent_variable`.
    parameters : dict
        Optimized parameters, see
        :func:`~pyH2A.Utilities.Analysis_Utilities.analysis_utilities.process_parameters`.
    results : dict
        Results of the optimization: optimal value of each parameter
        ('Optimal parameters'), dependent variable at the optimum
        ('Optimal result') and for the base case ('Base case result'),
        final message ('Message') and number of model evaluations of the
        optimizer ('Model evaluations').

    Notes
    -----
    The optimization is performed with
    :func:`scipy.optimize.differential_evolution`, a global optimizer.
    Settings which are not specified use the defaults of SciPy.
    '''

    def __init__(self,
                 input_file,
                 run = True):
        self._set_up()

        if run:
            self._run(input_file)

    def _set_up(self):
        '''Define the input of the analysis.'''

        self.input_dict = {
            'Dependent variable': {
                '<...>': {
                    'Path to variable': {
                        'type': {str},
                    },
                    'Variable unit': {
                        'type': {str},
                    },
                    # Only used by `Monte_Carlo_Analysis`, which reads the same table.
                    'Target range': {
                        'type': {str},
                        'optional': True,
                    },
                    'description': (
                        'The dependent variable to be optimized, including its path and unit. '
                        'If several rows are given, the first one is used.'
                    ),
                },
            },
            'Optimization_Analysis': {
                'Direction': {
                    'Value': {
                        'type': {str},
                        'options': {'minimize', 'maximize'},
                    },
                    'description': 'Direction of the optimization.',
                },
                'Population size': {
                    'Value': {
                        'type': {int},
                    },
                    'optional': True,
                    'description': (
                        'Number of candidates per optimized parameter in each iteration of the '
                        'optimizer.'
                    ),
                },
                'Maximum iterations': {
                    'Value': {
                        'type': {int},
                    },
                    'optional': True,
                    'description': (
                        'Number of iterations after which the optimizer stops, even if it has '
                        'not converged.'
                    ),
                },
                'Convergence tolerance': {
                    'Value': {
                        'type': {float},
                    },
                    'optional': True,
                    'description': (
                        'The optimizer stops when the standard deviation of the results of all '
                        'candidates is below this fraction of their mean.'
                    ),
                },
                'Random seed': {
                    'Value': {
                        'type': {int},
                    },
                    'optional': True,
                    'description': 'Seed for the random number generator of the optimizer.',
                },
                'Output File': {
                    'Value': {
                        'type': {str},
                    },
                    'optional': True,
                    'description': 'Path to the text file in which the results are saved.',
                },
            },
            'Parameters - Optimization_Analysis': {
                '<...>': {
                    'Parameter path': {
                        'type': {str},
                    },
                    'Values': {
                        'type': {str},
                    },
                    'description': (
                        'The parameters to be optimized. "Parameter path": path to the parameter '
                        'in the input file, without braces and unit. "Values": bounds of the '
                        'parameter in the format "value A; value B".'
                    ),
                },
            },
        }

    def _run(self, input_file):
        '''Read the input, perform the optimization and save its results.

        Parameters
        ----------
        input_file : str
            Path to input file.
        '''

        self.input_file = input_file
        self.inp = convert_input_to_dictionary(input_file)
        self.read_input(self.inp)
        check_output_file('Optimization_Analysis', self.settings)
        self.perform_optimization()

        if 'Output File' in self.settings:
            self.save_results(self.settings['Output File']['Value'])

    def read_input(self, inp):
        '''Read dependent variable, parameters and settings.

        Parameters
        ----------
        inp : dict
            Input dictionary of the model.
        '''

        inp_resolved = input_resolver_function(
            self.input_dict,
            Inp_Wrapper(inp),
            'Optimization_Analysis',
        )

        self.settings = inp_resolved['Optimization_Analysis']
        self.dependent_variable = read_dependent_variable(inp_resolved['Dependent variable'])
        self.parameters = process_parameters(
            inp_resolved['Parameters - Optimization_Analysis'],
            inp,
        )

    def optimize(self, inp):
        '''Optimize the parameters for the given input.

        Parameters
        ----------
        inp : dict
            Input dictionary of the model. It is not modified.

        Returns
        -------
        optimal_values : ndarray
            Optimal parameter values (the position of each parameter is
            given by its 'Index').
        optimal_result : float
            Value of the dependent variable at the optimum.
        optimizer_result : scipy.optimize.OptimizeResult
            Complete result of the optimizer.
        '''

        sign = OPTIMIZATION_SIGNS[self.settings['Direction']['Value']]
        bounds = [tuple(parameter['Values']) for parameter in self.parameters.values()]
        optimizer_settings = {
            keyword: self.settings[name]['Value']
            for name, keyword in OPTIMIZER_SETTINGS.items()
            if name in self.settings
        }

        optimizer_result = differential_evolution(
            _evaluate_objective,
            bounds,
            args = (sign, inp, self.parameters, self.dependent_variable),
            **optimizer_settings,
        )

        return optimizer_result.x, sign * optimizer_result.fun, optimizer_result

    def perform_optimization(self):
        '''Optimize the parameters of the base case.

        Returns
        -------
        self.results : dict
            Results of the optimization, see class attributes.

        Raises
        ------
        ValueError
            If the dependent variable is not a finite number at the
            optimum.
        '''

        with summarize_warnings():
            base_case_result = substitute_parameters_and_run(
                {},
                np.array([]),
                self.inp,
                self.dependent_variable,
            )
            optimal_values, optimal_result, optimizer_result = self.optimize(self.inp)

        if not np.isfinite(optimal_result):
            raise ValueError(
                f"'Dependent variable > {self.dependent_variable['Name']}' is "
                f"{optimal_result} at the optimum {optimal_values}."
            )

        self.results = {
            'Optimal parameters': dict(zip(self.parameters, optimal_values)),
            'Optimal result': optimal_result,
            'Base case result': base_case_result,
            'Message': optimizer_result.message,
            'Model evaluations': optimizer_result.nfev,
        }

        logger.info(
            'Optimal %s: %s (base case: %s)',
            self.dependent_variable['Label'],
            optimal_result,
            base_case_result,
        )

        if not optimizer_result.success:
            logger.warning(
                'The optimization did not complete successfully, so that the result may '
                'not be the optimum: %s',
                optimizer_result.message,
            )

    def save_results(self, file_name):
        '''Save the results as Markdown tables.

        Parameters
        ----------
        file_name : str
            Path to the results file.
        '''

        optimization = {
            'Dependent variable': {'Value': self.dependent_variable['Name']},
            'Variable unit': {'Value': self.dependent_variable['Unit']},
            'Direction': {'Value': self.settings['Direction']['Value']},
            'Optimal result': {'Value': self.results['Optimal result']},
            'Base case result': {'Value': self.results['Base case result']},
            'Message': {'Value': self.results['Message']},
            'Model evaluations': {'Value': self.results['Model evaluations']},
        }
        optimal_parameters = {}

        for name, parameter in self.parameters.items():
            lower_bound, upper_bound = parameter['Values']

            optimal_parameters[name] = {
                'Parameter path': reverse_parameter_to_string(parameter['Parameter']),
                'Lower bound': lower_bound,
                'Upper bound': upper_bound,
                'Base value': parameter['Reference'],
                'Optimal value': self.results['Optimal parameters'][name],
            }

        tables = {'Optimization': optimization, 'Optimal parameters': optimal_parameters}
        save_results_tables(file_name, tables, self.input_file)

    def get_output(self) -> dict:
        '''Get the results which are written to the output file.

        Returns
        -------
        dict
            Dependent variable and the results of the optimization.
        '''

        return {
            'Dependent variable': self.dependent_variable['Name'],
            'Unit': self.dependent_variable['Unit'],
            **self.results,
        }
