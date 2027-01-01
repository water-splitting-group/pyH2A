from __future__ import annotations

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.axes import Axes
from matplotlib.figure import Figure

from pyH2A.Analysis.Monte_Carlo_Analysis import Monte_Carlo_Analysis
from pyH2A.Discounted_Cash_Flow import Discounted_Cash_Flow
from pyH2A.Utilities.input_modification import (
    convert_input_to_dictionary,
    Inp_Wrapper,
)
from pyH2A.Utilities.IO import input_resolver_function
from pyH2A.Utilities.output_utilities import Figure_Lean, insert_image


class Comparative_MC_Analysis:
    '''Comparison of the Monte Carlo analyses of different models.

    The dependent variable can be e.g. the levelized cost or a life
    cycle impact. It has to be the same for all models.

    Parameters
    ----------
    Comparative_MC_Analysis > [...] > Value : str
        Path to the input file of a model, which has to contain a
        `Monte_Carlo_Analysis`. The row name is an arbitrary name of the
        model.
    Comparative_MC_Analysis > [...] > Image : str, optional
        Path to an image of the model, which is shown in the plots.

    Attributes
    ----------
    models : dict
        For each model, its Monte Carlo analysis ('Model') and, if
        specified, the path to its image ('Image').
    dependent_variable : dict
        Dependent variable of all models, see
        :func:`~pyH2A.Utilities.Analysis_Utilities.analysis_utilities.read_dependent_variable`.
    target_range : ndarray
        Target range of the dependent variable of all models.

    Notes
    -----
    The names and colors shown in the plots are read from the `Display
    Parameters` table in the input file of each model. If `Input File`
    is specified in the `Monte_Carlo_Analysis` table of a model, its saved
    results are read instead of performing the simulation again.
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
            'Comparative_MC_Analysis': {
                '<...>': {
                    'Value': {
                        'type': {str},
                    },
                    'Image': {
                        'type': {str},
                        'optional': True,
                    },
                    'description': (
                        'Path to the input file of a model, which has to contain a '
                        '"Monte_Carlo_Analysis". "Image": path to an image of the model.'
                    ),
                },
            },
        }

    def _run(self, input_file: str) -> None:
        '''Read the input and perform the Monte Carlo analysis of all models.

        Parameters
        ----------
        input_file : str
            Path to input file.
        '''

        self.inp = convert_input_to_dictionary(input_file)
        inp_resolved = input_resolver_function(
            self.input_dict,
            Inp_Wrapper(self.inp),
            'Comparative_MC_Analysis',
        )

        self.models = self.get_models(inp_resolved['Comparative_MC_Analysis'])
        self.check_consistency()

        first_model = list(self.models.values())[0]['Model']
        self.dependent_variable = first_model.dependent_variable
        self.target_range = first_model.target_range

    def get_models(self, models_inp: dict) -> dict:
        '''Perform the Monte Carlo analysis of each model.

        Parameters
        ----------
        models_inp : dict
            Resolved `Comparative_MC_Analysis` table.

        Returns
        -------
        models : dict
            Monte Carlo analysis ('Model') and, if specified, path to the
            image ('Image') of each model.
        '''

        models = {}

        for name, row in models_inp.items():
            # The base case of each model is evaluated to report its unused
            # inputs, which the Monte Carlo analysis does not do.
            Discounted_Cash_Flow(row['Value'], print_info = False)
            models[name] = {'Model': Monte_Carlo_Analysis(row['Value'])}

            if 'Image' in row:
                models[name]['Image'] = row['Image']

        return models

    def check_consistency(self) -> None:
        '''Check that all models have the same dependent variable and target range.

        Raises
        ------
        ValueError
            If the dependent variable (name or unit) or its target range
            differs between the models.
        '''

        reference_name = list(self.models)[0]
        reference = self.models[reference_name]['Model']

        for name, entry in self.models.items():
            model = entry['Model']
            label = model.dependent_variable['Label']
            reference_label = reference.dependent_variable['Label']

            if label != reference_label:
                raise ValueError(
                    f"The dependent variable of 'Comparative_MC_Analysis > {name}' is '{label}', "
                    f"but '{reference_label}' for '{reference_name}'."
                )

            if not np.array_equal(model.target_range, reference.target_range):
                raise ValueError(
                    f"The target range of 'Comparative_MC_Analysis > {name}' is "
                    f"{model.target_range}, but {reference.target_range} for '{reference_name}'."
                )

    def get_output(self) -> dict:
        '''Get the results which are written to the output file.

        Returns
        -------
        dict
            Results of the Monte Carlo analysis of each model.
        '''

        return {name: entry['Model'].get_output() for name, entry in self.models.items()}

    def plot_comparative_distance_histogram(self,
                                            ax: np.ndarray | list[Axes] | None = None,
                                            figure_lean: bool = True,
                                            table_kwargs: dict = {},
                                            image_kwargs: dict = {},
                                            plot_kwargs: dict = {},
                                            hist_kwargs: dict = {},
                                            **kwargs) -> Figure | None:
        '''Plot the development distance histograms of all models.

        Parameters
        ----------
        ax : ndarray or list of matplotlib.axes, optional
            Axes objects in which the histograms are drawn, one per model.
            Default is None, creating new plot.
        figure_lean : bool, optional
            If figure_lean is True, matplotlib.fig object is returned.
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
        hist_kwargs : dict, optional
            Dictionary containing optional keyword arguments for
            :func:`~pyH2A.Analysis.Monte_Carlo_Analysis.Monte_Carlo_Analysis.plot_distance_histogram`
        **kwargs :
            Additional `kwargs` passed to
            :func:`~pyH2A.Utilities.output_utilities.Figure_Lean`

        Returns
        -------
        figure : matplotlib.fig or None
            matplotlib.fig is returned if `figure_lean` is True.
        '''

        model_number = len(self.models)

        kwargs = {
            'left': 0.2,
            'right': 0.55,
            'bottom': 0.15,
            'top': 0.9,
            'hspace': 0.2,
            'nrows': model_number,
            'ncols': 1,
            'sharex': True,
            'fig_width': 11,
            'fig_height': 1.7 * model_number,
            'font_size': 12,
            'name': 'Monte_Carlo_Comparative_Distance_Histogram',
            **kwargs,
            **plot_kwargs,
        }
        table_kwargs = {'colWidths': [0.55, 0.25, 0.07, 0.25], **table_kwargs}
        image_kwargs = {'x': -0.35, 'y': 0.5, 'zoom': 0.08, **image_kwargs}

        if ax is None:
            figure = Figure_Lean(**kwargs)
            ax = figure.ax

        # A figure with a single row contains one axes object instead of an array.
        model_axes = np.atleast_1d(ax)

        for position, (model_ax, entry) in enumerate(zip(model_axes, self.models.values())):
            entry['Model'].plot_distance_histogram(
                ax = model_ax,
                figure_lean = False,
                xlabel = position == model_number - 1,
                title = position == 0,
                table_kwargs = table_kwargs,
                **hist_kwargs,
            )

            if 'Image' in entry:
                insert_image(ax = model_ax, **{**image_kwargs, 'path': entry['Image']})

        if not figure_lean:
            return None

        figure.execute()
        return figure.fig

    def plot_comparative_distance_response_relationship(self,
                                                        ax: Axes | None = None,
                                                        figure_lean: bool = True,
                                                        table_kwargs: dict = {},
                                                        image_kwargs: dict = {},
                                                        plot_kwargs: dict = {},
                                                        dist_kwargs: dict = {},
                                                        **kwargs) -> Figure | None:
        '''Plot development distance and dependent variable of all models.

        Parameters
        ----------
        ax : matplotlib.axes, optional
            Axes object in which plot is drawn. Default is None, creating
            new plot.
        figure_lean : bool, optional
            If figure_lean is True, matplotlib.fig object is returned.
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
        dist_kwargs : dict, optional
            Dictionary containing optional keyword arguments for
            :func:`~pyH2A.Analysis.Monte_Carlo_Analysis.Monte_Carlo_Analysis.plot_distance_response_relationship`
        **kwargs :
            Additional `kwargs` passed to
            :func:`~pyH2A.Utilities.output_utilities.Figure_Lean`

        Returns
        -------
        figure : matplotlib.fig or None
            matplotlib.fig is returned if `figure_lean` is True.
        '''

        kwargs = {
            'left': 0.08,
            'right': 0.43,
            'top': 0.92,
            'fig_width': 10,
            'fig_height': 6,
            'font_size': 12,
            'name': 'Monte_Carlo_Comparative_Distance_Response_Relationship',
            **kwargs,
            **plot_kwargs,
        }
        table_kwargs = {'height': 0.23, **table_kwargs}
        image_kwargs = {'x': 1.2, 'zoom': 0.08, **image_kwargs}
        dist_kwargs = {'legend_loc': 'upper right', **dist_kwargs}

        if ax is None:
            figure = Figure_Lean(**kwargs)
            ax = figure.ax

        for position, entry in enumerate(self.models.values()):
            # The parameter tables are placed below each other.
            table_position = 1 - 1.1 * position / len(self.models) - table_kwargs['height']

            entry['Model'].plot_distance_response_relationship(
                ax = ax,
                figure_lean = False,
                table_kwargs = {**table_kwargs, 'ypos': table_position},
                **dist_kwargs,
            )

            if 'Image' in entry:
                image_position = {'path': entry['Image'], 'y': table_position + 0.12}
                insert_image(ax = ax, **{**image_kwargs, **image_position})

        if not figure_lean:
            return None

        figure.execute()
        return figure.fig

    def plot_combined_distance(self,
                               fig_width: float = 12,
                               fig_height: float = 2,
                               table_kwargs: dict = {},
                               image_kwargs: dict = {},
                               plot_kwargs: dict = {},
                               dist_kwargs: dict = {},
                               hist_kwargs: dict = {},
                               **kwargs) -> Figure:
        '''Plot distance/response relationship and distance histograms together.

        Parameters
        ----------
        fig_width : float, optional
            Width of figure in inches.
        fig_height : float, optional
            Height of figure per model in inches.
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
        dist_kwargs : dict, optional
            Dictionary containing optional keyword arguments for
            :func:`~pyH2A.Analysis.Monte_Carlo_Analysis.Monte_Carlo_Analysis.plot_distance_response_relationship`
        hist_kwargs : dict, optional
            Dictionary containing optional keyword arguments for
            :func:`~pyH2A.Analysis.Monte_Carlo_Analysis.Monte_Carlo_Analysis.plot_distance_histogram`
        **kwargs :
            Additional `kwargs` passed to
            :func:`~pyH2A.Utilities.output_utilities.Figure_Lean`

        Returns
        -------
        figure : matplotlib.fig
            matplotlib.fig is returned.
        '''

        kwargs = {
            'left': 0.04,
            'right': 0.675,
            'bottom': 0.15,
            'top': 0.9,
            'hspace': 0.2,
            'wspace': 0.62,
            'name': 'Monte_Carlo_Combined_Plot',
            **kwargs,
            **plot_kwargs,
        }
        image_kwargs = {'x': -0.4, **image_kwargs}
        dist_kwargs = {'parameter_table': False, 'legend_loc': 'upper right', **dist_kwargs}

        model_number = len(self.models)
        fig = plt.figure(figsize = (fig_width, fig_height * model_number))
        grid = fig.add_gridspec(model_number, 2)
        relationship_ax = fig.add_subplot(grid[:, 0])
        histogram_axes = [fig.add_subplot(grid[row, 1]) for row in range(model_number)]
        figure = Figure_Lean(provided_figure_and_axis = (fig, relationship_ax), **kwargs)

        for entry in self.models.values():
            entry['Model'].plot_distance_response_relationship(
                ax = relationship_ax,
                figure_lean = False,
                **dist_kwargs,
            )

        self.plot_comparative_distance_histogram(
            ax = histogram_axes,
            figure_lean = False,
            table_kwargs = table_kwargs,
            image_kwargs = image_kwargs,
            hist_kwargs = hist_kwargs,
        )

        label_format = {'transform': relationship_ax.transAxes, 'size': 24, 'weight': 'bold'}
        relationship_ax.text(-0.16, 1.04, 'A', **label_format)
        relationship_ax.text(1.36, 1.04, 'B', **label_format)

        figure.execute()
        return fig
