import numpy as np

from pyH2A.Utilities.Analysis_Utilities.analysis_utilities import (
    check_output_file,
    format_parameter_value,
    read_dependent_variable,
    process_parameters,
    save_results_tables,
    substitute_parameters_and_run,
)
from pyH2A.Utilities.IO import input_resolver_function
from pyH2A.Utilities.input_modification import (
    convert_input_to_dictionary,
    reverse_parameter_to_string,
    Inp_Wrapper,
)
from pyH2A.Utilities.logger import summarize_warnings
from pyH2A.Utilities.output_utilities import (
    make_bold,
    Figure_Lean,
)


class Sensitivity_Analysis:
    '''Sensitivity analysis of a pyH2A model.

    The dependent variable can be e.g. the levelized cost or a life
    cycle impact.

    Parameters
    ----------
    Dependent variable > [...] > Path to variable : str
        Path to the dependent variable in the model (top key > middle
        key > bottom key format, e.g. Dependent Variables > Levelized
        cost > Value). The row name is the display name of the dependent
        variable. If several rows are given, the first one is used.
    Dependent variable > [...] > Variable unit : str
        Unit in which the dependent variable is analyzed and reported
        (e.g. USD/kg[H2]).
    Sensitivity_Analysis > Output File > Value : str, optional
        Path to the text file in which the results are saved.
    Parameters - Sensitivity_Analysis > [...] > Parameter path : str
        Path to parameter in input file (top key > middle key > bottom
        key format, without braces and unit, e.g. Photovoltaic >
        Efficiency > Value). The row name is the display name of the
        parameter, e.g. used for axis labels.
    Parameters - Sensitivity_Analysis > [...] > Type : str
        Type of parameter values. If `Type` is 'value', provided values
        are used as is. If `Type` is 'factor', provided values are
        multiplied with base value of parameter in input file.
    Parameters - Sensitivity_Analysis > [...] > Values : str
        Value pair for which the model is evaluated, in the format
        value A; value B (order is irrelevant), e.g. '18%; 30%'.
        Typically, one value is lower and the other one higher than the
        base value. 'Base' or 'Reference' can be used for the base value
        of parameters of type 'value'.

    Attributes
    ----------
    dependent_variable : dict
        Dependent variable, see
        :func:`~pyH2A.Utilities.Analysis_Utilities.analysis_utilities.read_dependent_variable`.
    parameters : dict
        Varied parameters, see
        :func:`~pyH2A.Utilities.Analysis_Utilities.analysis_utilities.process_parameters`.
    base_value : float
        Dependent variable of the base case.
    results : dict
        For each parameter, its lower and upper value ('Values') and the
        corresponding values of the dependent variable ('Dependent
        variable').

    Notes
    -----
    One parameter is changed at a time, all others keep their base
    values. The results can be plotted by requesting
    `sensitivity_box_plot` in a `Methods - Sensitivity_Analysis` table.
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
                        'The dependent variable to be analyzed, including its path and unit. '
                        'If several rows are given, the first one is used.'
                    ),
                },
            },
            'Sensitivity_Analysis': {
                'Output File': {
                    'Value': {
                        'type': {str},
                    },
                    'optional': True,
                    'description': 'Path to the text file in which the results are saved.',
                },
            },
            'Parameters - Sensitivity_Analysis': {
                '<...>': {
                    'Parameter path': {
                        'type': {str},
                    },
                    'Type': {
                        'type': {str},
                        'options': {'value', 'factor'},
                    },
                    'Values': {
                        'type': {str},
                    },
                    'description': (
                        'The parameters to be varied. "Parameter path": path to the parameter '
                        'in the input file, without braces and unit. "Type": "value" (values '
                        'are used as is) or "factor" (values are multiplied with the base '
                        'value). "Values": value pair in the format "value A; value B".'
                    ),
                },
            },
        }

    def _run(self, input_file):
        '''Read the input, perform the analysis and save its results.

        Parameters
        ----------
        input_file : str
            Path to input file.
        '''

        self.input_file = input_file
        self.inp = convert_input_to_dictionary(input_file)
        inp_resolved = input_resolver_function(
            self.input_dict,
            Inp_Wrapper(self.inp),
            'Sensitivity_Analysis',
        )

        self.dependent_variable = read_dependent_variable(inp_resolved['Dependent variable'])
        self.parameters = process_parameters(
            inp_resolved['Parameters - Sensitivity_Analysis'],
            self.inp,
            keys = ['Parameter path', 'Values', 'Type'],
        )

        settings = inp_resolved['Sensitivity_Analysis']
        check_output_file('Sensitivity_Analysis', settings)

        with summarize_warnings():
            self.perform_sensitivity_analysis()

        if 'Output File' in settings:
            self.save_results(settings['Output File']['Value'])

    def perform_sensitivity_analysis(self):
        '''Evaluate the model for the base case and for each parameter value.

        Returns
        -------
        self.base_value : float
            Dependent variable of the base case.
        self.results : dict
            For each parameter, its lower and upper value ('Values') and
            the corresponding values of the dependent variable
            ('Dependent variable'), as ndarrays.

        Notes
        -----
        One parameter is changed at a time, all others keep their base
        values.
        '''

        self.base_value = substitute_parameters_and_run(
            {},
            np.array([]),
            self.inp,
            self.dependent_variable,
        )
        self.results = {}

        for name, parameter in self.parameters.items():
            single_parameter = {name: {**parameter, 'Index': 0}}
            dependent_values = [
                substitute_parameters_and_run(
                    single_parameter,
                    np.array([value]),
                    self.inp,
                    self.dependent_variable,
                )
                for value in parameter['Values']
            ]

            self.results[name] = {
                'Values': parameter['Values'],
                'Dependent variable': np.array(dependent_values),
            }

    def save_results(self, file_name):
        '''Save the results as Markdown tables.

        Parameters
        ----------
        file_name : str
            Path to the results file.
        '''

        base_case = {
            self.dependent_variable['Name']: {
                'Value': self.base_value,
                'Unit': self.dependent_variable['Unit'],
            },
        }
        sensitivity = {}

        for name, result in self.results.items():
            parameter = self.parameters[name]
            lower_value, upper_value = result['Values']
            lower_result, upper_result = result['Dependent variable']

            sensitivity[name] = {
                'Parameter path': reverse_parameter_to_string(parameter['Parameter']),
                'Type': parameter['Type'],
                'Base value': parameter['Reference'],
                'Lower value': lower_value,
                'Upper value': upper_value,
                'Dependent variable (lower value)': lower_result,
                'Dependent variable (upper value)': upper_result,
            }

        tables = {'Base case': base_case, 'Sensitivity': sensitivity}
        save_results_tables(file_name, tables, self.input_file)

    def get_output(self) -> dict:
        '''Get the results which are written to the output file.

        Returns
        -------
        dict
            Dependent variable, its base value and the results of each
            parameter.
        '''

        return {
            'Dependent variable': self.dependent_variable['Name'],
            'Unit': self.dependent_variable['Unit'],
            'Base value': self.base_value,
            'Parameters': self.results,
        }

    def format_parameter_label(self,
                               name,
                               format_cutoff):
        '''Format the axis label of a parameter.

        Parameters
        ----------
        name : str
            Name of the parameter.
        format_cutoff : int
            Length of number string above which dynamic formatting is
            applied.

        Returns
        -------
        str
            Name of the parameter, followed by the value with the lowest
            result, the base value and the value with the highest result.

        Examples
        --------
        With a base value of 0.2, where a higher value lowers the result:

        >>> sensitivity.format_parameter_label('Efficiency', 7)
        '$\\\\bf{Efficiency}$ \\n0.3, 0.2, 0.18'
        '''

        parameter = self.parameters[name]
        result = self.results[name]
        order = np.argsort(result['Dependent variable'])
        low_value, high_value = result['Values'][order]

        shown_values = [
            format_parameter_value(value, parameter, format_cutoff)
            for value in (low_value, parameter['Reference'], high_value)
        ]

        return f'{make_bold(name)}\n{", ".join(shown_values)}'

    def sensitivity_box_plot(self,
                             ax = None,
                             figure_lean = True,
                             height = 0.8,
                             label_offset = 0.02,
                             lim_extra = 0.2,
                             format_cutoff = 7,
                             xlabel_string = None,
                             plot_kwargs = {},
                             **kwargs):
        '''Plot the change of the dependent variable for each parameter.

        Parameters
        ----------
        ax : matplotlib.axes, optional
            Axes object in which plot is drawn. Default is None, creating
            new plot.
        figure_lean : bool, optional
            If figure_lean is True, matplotlib.fig object is returned.
        height : float, optional
            Height of bars.
        label_offset : float, optional
            Offset for bar labels, as fraction of the range of results.
        lim_extra : float, optional
            Fractional increase of x axis limits.
        format_cutoff : int, optional
            Length of number string above which dynamic formatting is
            applied.
        xlabel_string : str or None, optional
            String for x axis label. If `None`, the label of the
            dependent variable is used.
        plot_kwargs : dict, optional
            Dictionary containing optional keyword arguments for
            :func:`~pyH2A.Utilities.output_utilities.Figure_Lean`, has
            priority over `**kwargs`.
        **kwargs :
            Additional `kwargs` passed to
            :func:`~pyH2A.Utilities.output_utilities.Figure_Lean`

        Returns
        -------
        figure : matplotlib.fig or None
            matplotlib.fig is returned if `figure_lean` is True.

        Notes
        -----
        Parameters are sorted by their highest result, with the largest
        one at the top. Decreases of the dependent variable are shown in
        green and increases in red.
        '''

        kwargs = {
            'left': 0.5,
            'right': 0.97,
            'bottom': 0.2,
            'top': 0.95,
            'fig_width': 10,
            'fig_height': 4,
            'name': 'Sensitivity_Box_Plot',
            **kwargs,
            **plot_kwargs,
        }

        if ax is None:
            figure = Figure_Lean(**kwargs)
            ax = figure.ax

        if xlabel_string is None:
            xlabel_string = self.dependent_variable['Label']

        names = sorted(
            self.results,
            key = lambda name: np.amax(self.results[name]['Dependent variable']),
        )
        labels = [self.format_parameter_label(name, format_cutoff) for name in names]
        dependent_values = np.array(
            [np.sort(self.results[name]['Dependent variable']) for name in names]
        )

        minimum = min(np.amin(dependent_values), self.base_value)
        maximum = max(np.amax(dependent_values), self.base_value)
        results_range = maximum - minimum
        offset = label_offset * results_range

        for position, (low_result, high_result) in enumerate(dependent_values):
            self.draw_bar(ax, position, low_result, height)
            self.draw_bar(ax, position, high_result, height)

            ax.text(
                low_result - offset,
                position,
                f'{low_result:.3g}',
                va = 'center',
                ha = 'right',
            )
            ax.text(
                high_result + offset,
                position,
                f'{high_result:.3g}',
                va = 'center',
                ha = 'left',
            )

        ax.axvline(self.base_value, linestyle = '--', color = 'black')
        ax.set_xlabel(xlabel_string)
        ax.set_yticks(np.arange(len(names)), labels = labels)
        ax.set_xlim(minimum - lim_extra * results_range, maximum + lim_extra * results_range)
        ax.grid(color = 'grey', linestyle = '--', linewidth = 0.2)

        if not figure_lean:
            return None

        figure.execute()
        return figure.fig

    def draw_bar(self,
                 ax,
                 position,
                 result,
                 height):
        '''Draw the bar between the base case and a result.

        Parameters
        ----------
        ax : matplotlib.axes
            Axes object in which the bar is drawn.
        position : int
            Position of the bar on the y axis.
        result : float
            Value of the dependent variable.
        height : float
            Height of the bar.
        '''

        change = result - self.base_value
        color = 'darkgreen'

        if change > 0:
            color = 'darkred'

        ax.barh(
            position,
            change,
            height = height,
            left = self.base_value,
            color = color,
        )
