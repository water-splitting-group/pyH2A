from __future__ import annotations

import logging
from collections.abc import Callable, Sequence

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.axes import Axes
from matplotlib.figure import Figure
from scipy.optimize import least_squares

from pyH2A.Analysis.Monte_Carlo_Analysis import Monte_Carlo_Analysis, calculate_distance
from pyH2A.Utilities.find_nearest import find_nearest
from pyH2A.Utilities.input_modification import (
    convert_input_to_dictionary,
    file_import,
    Inp_Wrapper,
    parse_parameter,
    read_textfile,
)
from pyH2A.Utilities.IO import input_resolver_function
from pyH2A.Utilities.output_utilities import Figure_Lean, insert_image

logger = logging.getLogger(__name__)


def calculate_linear_model(coefficients: np.ndarray,
                           x_values: np.ndarray) -> np.ndarray:
    '''Calculate a linear function.

    Parameters
    ----------
    coefficients : ndarray
        Slope and intercept.
    x_values : ndarray
        Values at which the function is calculated.

    Returns
    -------
    ndarray
        Function values.
    '''

    slope, intercept = coefficients

    return slope * x_values + intercept


def calculate_exponential_decline(coefficients: np.ndarray,
                                  x_values: np.ndarray) -> np.ndarray:
    '''Calculate an exponential decline.

    Parameters
    ----------
    coefficients : ndarray
        Initial value and rate of the decline.
    x_values : ndarray
        Values at which the function is calculated.

    Returns
    -------
    ndarray
        Function values.
    '''

    initial_value, rate = coefficients

    return initial_value * np.exp(-rate * x_values)


def _calculate_residuals(coefficients: np.ndarray,
                         x_values: np.ndarray,
                         y_values: np.ndarray,
                         model_function: Callable) -> np.ndarray:
    '''Calculate the difference between data and a model function.

    Parameters
    ----------
    coefficients : ndarray
        Coefficients of the model function.
    x_values : ndarray
        x values of the data.
    y_values : ndarray
        y values of the data.
    model_function : function
        Function with the arguments `coefficients` and `x_values`.

    Returns
    -------
    ndarray
        Residuals.
    '''

    return y_values - model_function(coefficients, x_values)


def fit_model(x_values: np.ndarray,
              y_values: np.ndarray,
              model_function: Callable) -> np.ndarray:
    '''Fit a model function with two coefficients to data.

    Parameters
    ----------
    x_values : ndarray
        x values of the data.
    y_values : ndarray
        y values of the data.
    model_function : function
        Function with the arguments `coefficients` and `x_values`.

    Returns
    -------
    ndarray
        Coefficients obtained by a least squares fit.

    Examples
    --------
    >>> fit_model(np.array([0., 1., 2.]), np.array([1., 3., 5.]), calculate_linear_model)
    array([2., 1.])
    '''

    result = least_squares(
        fun = _calculate_residuals,
        x0 = np.ones(2),
        args = (x_values, y_values, model_function),
    )

    return result.x


class Development_Distance_Time_Analysis:
    '''Relation between development distance and time, based on historical data.

    Parameters
    ----------
    Development_Distance_Time_Analysis > Input File > Value : str
        Path to text file containing historical values of the parameters
        specified in the Monte Carlo analysis (see Notes).
    Development_Distance_Time_Analysis > Log Normalization > Value : str
        If 'True', logarithmic normalization is used to calculate
        distances. If 'False', linear normalization is used. Logarithmic
        normalization is advised for historical data, to avoid outsized
        impacts of parameters which have changed by orders of magnitude.
    Development_Distance_Time_Analysis > Base Year > Value : int
        Year which corresponds to the base values of the parameters in the
        Monte Carlo analysis.
    Development_Distance_Time_Analysis > Extrapolation Limit Year > Value : int
        Year until which the development distance is extrapolated.

    Attributes
    ----------
    monte_carlo : Monte_Carlo_Analysis
        Monte Carlo analysis of the model. Its development distances are
        calculated in the same way as the historical ones.
    years : ndarray
        Year of each historical datapoint.
    historical_values : ndarray
        2D array with the parameter values of each historical datapoint
        (column of each parameter given by its 'Index').
    distances : ndarray
        Development distance of each historical datapoint.
    linear_coefficients, asymptotic_coefficients : ndarray
        Coefficients of the linear and asymptotic model, see
        `fit_historical_development_distance()`.
    years_extended : ndarray
        Years from the first datapoint to the extrapolation limit.
    linear_distance_model, asymptotic_distance_model : ndarray
        Development distance in `years_extended` according to each model.

    Notes
    -----
    The input file has to contain a `Monte_Carlo_Analysis` as well.

    The text file with historical data has to be tab separated. The first
    column contains the year of each datapoint, the other columns contain
    the corresponding parameter values, in the unit used in the
    `Parameters - Monte_Carlo_Analysis` table (factors for parameters of
    type 'factor'). The last line starting with `#` contains the tab
    separated column names: `Year` and the names of the parameters in the
    `Parameters - Monte_Carlo_Analysis` table. Parameters which are not in
    the text file are assumed to have been constant at their reference
    value.
    '''

    def __init__(self,
                 input_file: str,
                 run: bool = True) -> None:
        self._set_up()

        if run:
            self._run(input_file)

    def _set_up(self) -> None:
        '''Define the input of the analysis.'''

        self.input_dict = {
            'Development_Distance_Time_Analysis': {
                'Input File': {
                    'Value': {
                        'type': {str},
                    },
                    'description': (
                        'Path to tab separated text file containing historical values of the '
                        'parameters specified in the Monte Carlo analysis.'
                    ),
                },
                'Log Normalization': {
                    'Value': {
                        'type': {str},
                        'options': {'True', 'False'},
                    },
                    'description': (
                        'If "True", logarithmic instead of linear normalization is used to '
                        'calculate distances.'
                    ),
                },
                'Base Year': {
                    'Value': {
                        'type': {int},
                    },
                    'description': (
                        'Year which corresponds to the base values of the parameters in the '
                        'Monte Carlo analysis.'
                    ),
                },
                'Extrapolation Limit Year': {
                    'Value': {
                        'type': {int},
                    },
                    'description': 'Year until which the development distance is extrapolated.',
                },
            },
        }

    def _run(self, input_file: str) -> None:
        '''Read the input, perform the Monte Carlo analysis and fit the models.

        Parameters
        ----------
        input_file : str
            Path to input file.
        '''

        inp = convert_input_to_dictionary(input_file)
        inp_resolved = input_resolver_function(
            self.input_dict,
            Inp_Wrapper(inp),
            'Development_Distance_Time_Analysis',
        )
        settings = inp_resolved['Development_Distance_Time_Analysis']

        self.log_normalize = settings['Log Normalization']['Value'] == 'True'
        self.base_year = settings['Base Year']['Value']
        self.limit_year = settings['Extrapolation Limit Year']['Value']

        self.monte_carlo = Monte_Carlo_Analysis(input_file)

        self.import_historical_data(settings['Input File']['Value'])
        self.calculate_development_distances()
        self.fit_historical_development_distance()

    def import_historical_data(self, file_name: str) -> None:
        '''Import historical parameter values from a text file.

        Parameters
        ----------
        file_name : str
            Path to the text file, see Notes of the class.

        Raises
        ------
        KeyError
            If a column is not a parameter of the Monte Carlo analysis.

        Notes
        -----
        The data are stored in `self.years` and `self.historical_values`.
        '''

        data = read_textfile(file_name, delimiter = '\t')

        with file_import(file_name, mode = 'r') as file:
            header_lines = [line for line in file if line.startswith('#')]

        column_names = parse_parameter(header_lines[-1].strip(' #\n'), delimiter = '\t')

        parameters = self.monte_carlo.parameters
        reference_values = np.empty(len(parameters))

        for parameter in parameters.values():
            reference_values[parameter['Index']] = parameter['Reference']

        self.years = data[:, 0]
        self.historical_values = np.tile(reference_values, (len(data), 1))

        for column, name in enumerate(column_names[1:], start = 1):
            if name not in parameters:
                raise KeyError(
                    f"Column '{name}' of '{file_name}' is not contained in "
                    f"'Parameters - Monte_Carlo_Analysis' ({list(parameters)})."
                )

            self.historical_values[:, parameters[name]['Index']] = data[:, column]

        for name in parameters:
            if name not in column_names:
                logger.info(
                    "'%s' is not contained in '%s', using its reference value.",
                    name,
                    file_name,
                )

    def calculate_development_distances(self) -> None:
        '''Calculate historical and Monte Carlo development distances.

        Notes
        -----
        The historical distances are stored in `self.distances`. They are
        negative if a parameter was worse than its reference value, so
        that they are calculated by summing the normalized values. The
        Monte Carlo distances are recalculated in the same way.
        '''

        distance_settings = {'log_normalize': self.log_normalize, 'sum_distance': True}

        self.distances = calculate_distance(
            self.historical_values,
            self.monte_carlo.parameters,
            self.monte_carlo.principal,
            **distance_settings,
        )
        self.monte_carlo.development_distance(**distance_settings)
        self.monte_carlo.full_distance_response_relationship(**distance_settings)

    def fit_historical_development_distance(self) -> None:
        '''Fit a linear and an asymptotic model to the historical distances.

        Notes
        -----
        Both models are used to extrapolate the development distance until
        the extrapolation limit. They are fitted to the remaining distance
        (1 - development distance) as a function of the years since the
        first datapoint. The remaining distance of the asymptotic model
        declines exponentially, so that its development distance
        converges to 1.
        '''

        first_year = np.amin(self.years)
        years_since_start = self.years - first_year
        remaining_distances = 1 - self.distances

        self.linear_coefficients = fit_model(
            years_since_start,
            remaining_distances,
            calculate_linear_model,
        )
        self.asymptotic_coefficients = fit_model(
            years_since_start,
            remaining_distances,
            calculate_exponential_decline,
        )

        years_since_start_extended = np.arange(0, self.limit_year - first_year + 1)
        remaining_linear = calculate_linear_model(
            self.linear_coefficients,
            years_since_start_extended,
        )
        remaining_asymptotic = calculate_exponential_decline(
            self.asymptotic_coefficients,
            years_since_start_extended,
        )

        self.years_extended = years_since_start_extended + first_year
        self.linear_distance_model = 1 - remaining_linear
        self.asymptotic_distance_model = 1 - remaining_asymptotic

    def get_output(self) -> dict:
        '''Get the results which are written to the output file.

        Returns
        -------
        dict
            Historical development distances, coefficients of the fitted
            models and results of the Monte Carlo analysis.
        '''

        return {
            'Years': self.years,
            'Development distances': self.distances,
            'Linear coefficients': self.linear_coefficients,
            'Asymptotic coefficients': self.asymptotic_coefficients,
            'Monte Carlo analysis': self.monte_carlo.get_output(),
        }

    def determine_year_ticks(self,
                             distance_model: np.ndarray,
                             minimum_tick_distance: float = 0.1,
                             spacings: Sequence[int] = (1, 2, 3, 5, 10, 15, 20)
                             ) -> tuple[np.ndarray, np.ndarray]:
        '''Map years to development distances for a time axis.

        Parameters
        ----------
        distance_model : ndarray
            Modelled development distance in `self.years_extended`.
        minimum_tick_distance : float, optional
            Minimum allowable distance between year ticks in axis
            coordinates (0 to 1).
        spacings : sequence of int, optional
            Possible spacings of the year ticks, in ascending order. The
            first one which fulfills `minimum_tick_distance` is used (the
            last one if none does).

        Returns
        -------
        labels : ndarray
            Years, starting with the base year.
        distances : ndarray
            Development distance in each year. The base year corresponds
            to a distance of 0.

        Examples
        --------
        With a base year of 2020 and a development distance which
        increases by 0.04 per year:

        >>> analysis.determine_year_ticks(analysis.linear_distance_model)
        (array([2020, 2023, 2026, ...]), array([0., 0.12, 0.24, ...]))
        '''

        last_year = self.years_extended[distance_model <= 1][-1]

        for spacing in spacings:
            labels = np.arange(self.base_year, last_year + 1, spacing).astype(int)
            distances = distance_model[find_nearest(self.years_extended, labels)]
            distances[0] = 0

            if np.all(np.diff(distances) >= minimum_tick_distance):
                break

        return labels, distances

    def generate_time_axis(self,
                           ax: Axes,
                           distance_model: np.ndarray,
                           position: float,
                           axis_label: str,
                           color: tuple,
                           **label_kwargs) -> None:
        '''Add an x axis which maps development distance to time.

        Parameters
        ----------
        ax : matplotlib.axes
            Axes object with the development distance on the x axis.
        distance_model : ndarray
            Modelled development distance in `self.years_extended`.
        position : float
            y position of the time axis in axis coordinates.
        axis_label : str
            Label of the time axis.
        color : tuple
            Color of the time axis.
        **label_kwargs :
            Additional keyword arguments passed to
            `determine_year_ticks()`.
        '''

        labels, distances = self.determine_year_ticks(distance_model, **label_kwargs)

        time_ax = ax.twiny()
        time_ax.set_xlim(ax.get_xlim())
        time_ax.xaxis.set_ticks_position('bottom')
        time_ax.xaxis.set_label_position('bottom')
        time_ax.spines['bottom'].set_position(('axes', position))

        time_ax.set_xticks(distances, labels = labels)
        time_ax.set_xlabel(axis_label)

        time_ax.xaxis.label.set_color(color)
        time_ax.tick_params(axis = 'x', colors = color)
        time_ax.spines['bottom'].set_color(color)

    def generate_time_axes(self,
                           ax: Axes,
                           linear_axis_y_pos: float,
                           asymptotic_axis_y_pos: float,
                           linear_axis_label: str,
                           asymptotic_axis_label: str,
                           label_kwargs: dict) -> None:
        '''Add the time axes of the linear and the asymptotic model.

        Parameters
        ----------
        ax : matplotlib.axes
            Axes object with the development distance on the x axis.
        linear_axis_y_pos : float
            y position of linear model time axis in axis coordinates.
        asymptotic_axis_y_pos : float
            y position of asymptotic model time axis in axis coordinates.
        linear_axis_label : str
            Label of linear model time axis.
        asymptotic_axis_label : str
            Label of asymptotic model time axis.
        label_kwargs : dict
            Dictionary containing keyword arguments for
            `determine_year_ticks()`.
        '''

        colormap = plt.get_cmap('plasma')

        self.generate_time_axis(
            ax,
            self.linear_distance_model,
            linear_axis_y_pos,
            linear_axis_label,
            colormap(0.25),
            **label_kwargs,
        )
        self.generate_time_axis(
            ax,
            self.asymptotic_distance_model,
            asymptotic_axis_y_pos,
            asymptotic_axis_label,
            colormap(0.0),
            **label_kwargs,
        )

    def plot_distance_histogram(self,
                                ax: Axes | None = None,
                                figure_lean: bool = True,
                                linear_axis_y_pos: float = -0.4,
                                asymptotic_axis_y_pos: float = -0.8,
                                linear_axis_label: str = 'Year (linear model)',
                                asymptotic_axis_label: str = 'Year (asymptotic model)',
                                label_kwargs: dict = {},
                                hist_kwargs: dict = {},
                                table_kwargs: dict = {},
                                image_kwargs: dict = {},
                                plot_kwargs: dict = {},
                                **kwargs) -> Figure | None:
        '''Plot distance histogram with axes mapping development distance to time.

        Parameters
        ----------
        ax : matplotlib.axes, optional
            Axes object in which plot is drawn. Default is None, creating
            new plot.
        figure_lean : bool, optional
            If figure_lean is True, matplotlib.fig object is returned.
        linear_axis_y_pos : float, optional
            y position of linear model time axis in axis coordinates.
        asymptotic_axis_y_pos : float, optional
            y position of asymptotic model time axis in axis coordinates.
        linear_axis_label : str, optional
            Label of linear model time axis.
        asymptotic_axis_label : str, optional
            Label of asymptotic model time axis.
        label_kwargs : dict, optional
            Dictionary containing optional keyword arguments for
            :func:`~pyH2A.Analysis.Development_Distance_Time_Analysis.Development_Distance_Time_Analysis.determine_year_ticks`
        hist_kwargs : dict, optional
            Dictionary containing optional keyword arguments for
            :func:`~pyH2A.Analysis.Monte_Carlo_Analysis.Monte_Carlo_Analysis.plot_distance_histogram`
        table_kwargs : dict, optional
            Dictionary containing optional keyword arguments for
            :func:`~pyH2A.Analysis.Monte_Carlo_Analysis.Monte_Carlo_Analysis.render_parameter_table`
        image_kwargs : dict, optional
            Dictionary containing optional keyword arguments for
            :func:`~pyH2A.Utilities.output_utilities.insert_image`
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
        '''

        kwargs = {
            'left': 0.2,
            'right': 0.55,
            'bottom': 0.5,
            'top': 0.9,
            'fig_width': 10,
            'fig_height': 3.5,
            'font_size': 12,
            'name': 'Distance_Time_Histogram',
            **kwargs,
            **plot_kwargs,
        }

        if ax is None:
            figure = Figure_Lean(**kwargs)
            ax = figure.ax

        self.monte_carlo.plot_distance_histogram(
            ax = ax,
            figure_lean = False,
            xlabel = True,
            table_kwargs = table_kwargs,
            image_kwargs = image_kwargs,
            **hist_kwargs,
        )
        self.generate_time_axes(
            ax,
            linear_axis_y_pos,
            asymptotic_axis_y_pos,
            linear_axis_label,
            asymptotic_axis_label,
            label_kwargs,
        )

        if not figure_lean:
            return None

        figure.execute()
        return figure.fig

    def plot_distance_response_relationship(self,
                                            ax: Axes | None = None,
                                            figure_lean: bool = True,
                                            linear_axis_y_pos: float = -0.25,
                                            asymptotic_axis_y_pos: float = -0.5,
                                            linear_axis_label: str = 'Year (linear model)',
                                            asymptotic_axis_label: str = 'Year (asymptotic model)',
                                            label_kwargs: dict = {},
                                            dist_kwargs: dict = {},
                                            table_kwargs: dict = {},
                                            image_kwargs: dict = {},
                                            plot_kwargs: dict = {},
                                            **kwargs) -> Figure | None:
        '''Plot dependent variable against development distance and time.

        Parameters
        ----------
        ax : matplotlib.axes, optional
            Axes object in which plot is drawn. Default is None, creating
            new plot.
        figure_lean : bool, optional
            If figure_lean is True, matplotlib.fig object is returned.
        linear_axis_y_pos : float, optional
            y position of linear model time axis in axis coordinates.
        asymptotic_axis_y_pos : float, optional
            y position of asymptotic model time axis in axis coordinates.
        linear_axis_label : str, optional
            Label of linear model time axis.
        asymptotic_axis_label : str, optional
            Label of asymptotic model time axis.
        label_kwargs : dict, optional
            Dictionary containing optional keyword arguments for
            :func:`~pyH2A.Analysis.Development_Distance_Time_Analysis.Development_Distance_Time_Analysis.determine_year_ticks`
        dist_kwargs : dict, optional
            Dictionary containing optional keyword arguments for
            :func:`~pyH2A.Analysis.Monte_Carlo_Analysis.Monte_Carlo_Analysis.plot_distance_response_relationship`
        table_kwargs : dict, optional
            Dictionary containing optional keyword arguments for
            :func:`~pyH2A.Analysis.Monte_Carlo_Analysis.Monte_Carlo_Analysis.render_parameter_table`
        image_kwargs : dict, optional
            Dictionary containing optional keyword arguments for
            :func:`~pyH2A.Utilities.output_utilities.insert_image`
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
        '''

        kwargs = {
            'left': 0.09,
            'right': 0.5,
            'bottom': 0.4,
            'top': 0.95,
            'fig_width': 9,
            'fig_height': 4.5,
            'font_size': 12,
            'name': 'Distance_Response_Time_Relationship',
            **kwargs,
            **plot_kwargs,
        }
        dist_kwargs = {'legend_loc': 'upper right', 'xlim': [0, 1], **dist_kwargs}
        table_kwargs = {'xpos': 1.05, 'ypos': 0.5, 'height': 0.5, **table_kwargs}
        image_kwargs = {'x': 1.6, 'y': 0.2, 'zoom': 0.095, **image_kwargs}

        if ax is None:
            figure = Figure_Lean(**kwargs)
            ax = figure.ax

        self.monte_carlo.plot_distance_response_relationship(
            ax = ax,
            figure_lean = False,
            table_kwargs = table_kwargs,
            image_kwargs = image_kwargs,
            **dist_kwargs,
        )
        self.generate_time_axes(
            ax,
            linear_axis_y_pos,
            asymptotic_axis_y_pos,
            linear_axis_label,
            asymptotic_axis_label,
            label_kwargs,
        )

        if not figure_lean:
            return None

        figure.execute()
        return figure.fig

    def fill_target_years(self,
                          ax: Axes,
                          target_distances: Sequence[float],
                          distance_model: np.ndarray,
                          color: tuple) -> None:
        '''Fill the area below a model in the years of the target distances.

        Parameters
        ----------
        ax : matplotlib.axes
            Axes object with time on the x axis.
        target_distances : sequence of float
            Lower and upper target distance.
        distance_model : ndarray
            Modelled development distance in `self.years_extended`.
        color : tuple
            Color of the area.
        '''

        first_index, last_index = find_nearest(distance_model, target_distances)
        target_years = slice(first_index, last_index + 1)

        ax.fill_between(
            self.years_extended[target_years],
            distance_model[target_years],
            ax.get_ylim()[0],
            color = color,
        )

    def plot_distance_time_relationship(self,
                                        ax: Axes | None = None,
                                        figure_lean: bool = True,
                                        legend_loc: str = 'upper left',
                                        xlabel_string: str = 'Year',
                                        ylabel_string: str = 'Development distance',
                                        linear_label_string: str = 'Linear model',
                                        asymptotic_label_string: str = 'Asymptotic model',
                                        datapoint_label_string: str = ' historical distance',
                                        markersize: float = 10,
                                        color_future: bool = True,
                                        parameter_table: bool = True,
                                        target_distances: Sequence[float] | None = None,
                                        table_kwargs: dict = {},
                                        image_kwargs: dict = {},
                                        plot_kwargs: dict = {},
                                        **kwargs) -> Figure | None:
        '''Plot historical and extrapolated development distance against time.

        Parameters
        ----------
        ax : matplotlib.axes, optional
            Axes object in which plot is drawn. Default is None, creating
            new plot.
        figure_lean : bool, optional
            If figure_lean is True, matplotlib.fig object is returned.
        legend_loc : str, optional
            Controls location of legend in plot. Defaults to 'upper left'.
        xlabel_string : str, optional
            String for x axis label.
        ylabel_string : str, optional
            String for y axis label.
        linear_label_string : str, optional
            String for label of linear model.
        asymptotic_label_string : str, optional
            String for label of asymptotic model.
        datapoint_label_string : str, optional
            Second part of string for label of historical datapoints. The
            first part is the display name of the model.
        markersize : float, optional
            Size of markers in scatter plot.
        color_future : bool, optional
            Flag to control if the future (True) or the past (False)
            region of the plot is colored.
        parameter_table : bool, optional
            If parameter_table is True, the parameter table is shown in
            the plot.
        target_distances : sequence of float, optional
            Lower and upper target distance, which are highlighted in the
            plot together with the corresponding years.
        table_kwargs : dict, optional
            Dictionary containing optional keyword arguments for
            :func:`~pyH2A.Analysis.Monte_Carlo_Analysis.Monte_Carlo_Analysis.render_parameter_table`
        image_kwargs : dict, optional
            Dictionary containing optional keyword arguments for
            :func:`~pyH2A.Utilities.output_utilities.insert_image`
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
        '''

        kwargs = {
            'left': 0.09,
            'right': 0.5,
            'bottom': 0.15,
            'top': 0.95,
            'fig_width': 9,
            'fig_height': 4,
            'font_size': 12,
            'name': 'Distance_Time_Relationship',
            **kwargs,
            **plot_kwargs,
        }
        table_kwargs = {
            'xpos': 1.05,
            'ypos': 0.5,
            'height': 0.5,
            'edge_padding': 0.0,
            **table_kwargs,
        }
        image_kwargs = {'path': None, 'x': 1.6, 'y': 0.2, 'zoom': 0.095, **image_kwargs}

        if ax is None:
            figure = Figure_Lean(**kwargs)
            ax = figure.ax

        colormap = plt.get_cmap('plasma')
        linear_color = colormap(0.25)
        asymptotic_color = colormap(0.0)

        ax.plot(
            self.years_extended,
            self.linear_distance_model,
            color = linear_color,
            label = linear_label_string,
        )
        ax.plot(
            self.years_extended,
            self.asymptotic_distance_model,
            color = asymptotic_color,
            label = asymptotic_label_string,
        )
        ax.plot(
            self.years,
            self.distances,
            '.',
            color = self.monte_carlo.color,
            markersize = markersize,
            label = self.monte_carlo.display_name + datapoint_label_string,
        )

        # The limits are fixed, so that the colored regions do not extend them.
        ax.set_xlim(ax.get_xlim()[0], self.limit_year)
        ax.set_ylim(ax.get_ylim())
        first_colored_year, last_colored_year = ax.get_xlim()

        if color_future:
            first_colored_year = self.base_year
        else:
            last_colored_year = self.base_year

        ax.axhspan(0, 1, color = colormap(0.5), alpha = 0.1)
        ax.axvspan(first_colored_year, last_colored_year, color = colormap(0.75), alpha = 0.1)

        ax.set_xlabel(xlabel_string)
        ax.set_ylabel(ylabel_string)
        ax.legend(loc = legend_loc)
        ax.grid(color = 'grey', linestyle = '--', linewidth = 0.2, zorder = 0)

        if parameter_table:
            self.monte_carlo.render_parameter_table(ax, **table_kwargs)

        if image_kwargs['path'] is not None:
            insert_image(ax = ax, **image_kwargs)

        if target_distances is not None:
            ax.axhspan(*target_distances, color = 'gray', alpha = 0.3)
            self.fill_target_years(
                ax,
                target_distances,
                self.linear_distance_model,
                linear_color,
            )
            self.fill_target_years(
                ax,
                target_distances,
                self.asymptotic_distance_model,
                asymptotic_color,
            )

        if not figure_lean:
            return None

        figure.execute()
        return figure.fig
