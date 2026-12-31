.. _monte_carlo_guide_label:

==========================
Monte Carlo analysis guide
==========================

.. contents:: Table of Contents
    :depth: 2
    :local:
    :class: this-will-duplicate-information-and-it-is-still-useful-here

The :class:`~pyH2A.Analysis.Monte_Carlo_Analysis.Monte_Carlo_Analysis` module propagates
uncertainty in input parameters through a pyH2A model. Parameter values are sampled from uniform
distributions, the model is evaluated for each sample and the resulting values of a dependent
variable (e.g. the levelized cost or a life cycle impact) are analyzed: which samples reach a target
range and how far their parameters are from today's (base) values.

The analysis is requested by adding a ``# Monte_Carlo_Analysis`` table to the input file. It runs
after the base case when pyH2A is executed (``pyH2A run -i input.md -o output_directory``).

Input tables
============

Dependent variable
------------------

The dependent variable is specified in the ``Dependent variable`` table. The row name is its display
name (used for plot labels). ``Path to variable`` points to the value in the model (``top key >
middle key > bottom key``), ``Variable unit`` is the unit in which the dependent variable is analyzed
and ``Target range`` is given in that unit as ``lower; upper``. If the table has several rows, the
first one is used.

.. code-block:: markdown

	# Dependent variable

	Name | Path to variable | Variable unit | Target range
	--- | --- | --- | ---
	Levelized cost | Dependent Variables > Levelized cost > Value | USD/kg[H2] | 2.0; 2.5

Life cycle impacts are written to the same ``Dependent Variables`` table (see :doc:`lca_guide`), so
any impact category can be used as dependent variable as well.

Monte_Carlo_Analysis
--------------------

.. code-block:: markdown

	# Monte_Carlo_Analysis

	Name | Value
	--- | ---
	Samples | 10000
	Random seed | 2026
	Output File | Monte_Carlo_Output.npz

- ``Samples``: number of samples.
- ``Random seed`` (optional): seed of the random number generator. With a seed, the sampled
  parameter values, and hence all results, are reproducible. Without a seed, a random seed is
  drawn, so that every run draws different samples. The seed is stored in the results file.
- ``Output File`` (optional): path of the results file (NumPy ``.npz`` file) in which the samples
  and the values of the dependent variable are saved.
- ``Input File`` (optional): path of a results file (written via ``Output File``) which is read
  instead of performing the Monte Carlo analysis, see `Analyzing saved results`_.
- ``Optimize at every point`` (optional): if ``True``, an optimization is performed for every
  sample, see `Optimization at every point`_.

Parameters - Monte_Carlo_Analysis
---------------------------------

Each row of the ``Parameters - Monte_Carlo_Analysis`` table is a parameter which is varied. The row
name is the display name of the parameter (used for plot labels and tables). Each parameter can only be
listed once, otherwise an error is raised.

.. code-block:: markdown

	# Parameters - Monte_Carlo_Analysis

	Name | Parameter path | Type | Values
	--- | --- | --- | ---
	PV efficiency / - | Photovoltaic > Efficiency > Value | value | Base; 0.3
	Battery energy density / kWh/kg[battery] | Battery > Energy density > Value | value | Base; 0.25
	Electrolyzer efficiency / kg[H2]/kWh[electricity] | Electrolyzer > Hydrogen yield per unit energy > Value | value | Base; 0.022

- ``Parameter path``: path of the parameter in the input file (``top key > middle key > bottom key``,
  without braces and unit). The value at this location is replaced for each sample, so it is
  given in the unit of the respective row of the input file.
- ``Type``: ``value`` (the sampled values are used as they are) or ``factor`` (the sampled values
  are multiplied with the base value of the parameter).
- ``Values``: value range of the parameter, ``value A; value B`` (order is irrelevant). Percentages
  (e.g. ``80%``) can be used. If a value is given in percent, all values of the parameter are shown
  as percentages in the parameter table of the plots. For ``value`` parameters, ``Base`` (or ``Reference``) refers to the
  base value of the parameter in the input file. One end of the range is the reference value,
  the other one the limit value: ``Base; 0.3`` varies the parameter between its base value
  and 0.3, with 0.3 being the limit. For ``factor`` parameters, the reference is a factor of 1
  (e.g. ``1; 1.5``).

The order of the rows determines the order of the parameters in plots (e.g. x axis, y axis and color
in ``plot_colored_scatter``).

Display Parameters (optional)
-----------------------------

The name of the model and the color used in plots are read from the ``Display Parameters`` table
(defaults: ``Model`` and ``darkgreen``):

.. code-block:: markdown

	# Display Parameters

	Name | Value
	--- | ---
	Name | PV + E
	Color | darkblue

Monte Carlo simulation
======================

For each parameter (in the order of the parameters table), all samples are drawn at once from a
uniform distribution within its value range using :func:`numpy.random.default_rng`, seeded with
``Random seed``. The model (base case input file with the sampled parameter values) is then
evaluated for each sample, in parallel on all available CPUs, and the dependent variable is
retrieved in its ``Variable unit``. The results are stored in the ``results`` attribute (one row per
sample: the parameter values and, in the last column, the dependent variable).

Optimization at every point
===========================

If some parameters are design choices (e.g. the size of the battery), their best values depend on the
sampled parameters. With ``Optimize at every point``, these design parameters are optimized for every
sample. This only requires the regular tables of both analyses in one input file:

.. code-block:: markdown

	# Monte_Carlo_Analysis

	Name | Value
	--- | ---
	Samples | 100
	Optimize at every point | True
	Output File | Monte_Carlo_Output.npz

	# Parameters - Monte_Carlo_Analysis

	Name | Parameter path | Type | Values
	--- | --- | --- | ---
	PV efficiency / - | Photovoltaic > Efficiency > Value | value | Base; 0.3

	# Optimization_Analysis

	Name | Value
	--- | ---
	Direction | minimize
	Population size | 5

	# Parameters - Optimization_Analysis

	Name | Parameter path | Values
	--- | --- | ---
	Battery design capacity / MWh | Battery > Design capacity > Value | 300; 4000

- The dependent variable of a sample is its value at the optimum. Target range, development distance
  and plots use this value. The development distance only considers the varied parameters.
- The optimal parameter values are stored in ``results``, between the varied parameters and the
  dependent variable.
- Samples whose optimization does not complete successfully (e.g. because ``Maximum iterations`` is
  reached) are excluded from ``results``, and a warning with their parameter values is printed.
- If ``Output File`` is specified, a report is saved next to it, e.g.
  ``Monte_Carlo_Output_Optimization.txt`` for ``Monte_Carlo_Output.npz``. It contains the number of
  successful optimizations, the parameter values of the samples without successful optimization, and
  the mean, minimum, maximum and total number of model evaluations of the optimizations of all
  samples.
- A parameter cannot be varied and optimized at the same time.
- Reproducible results require a ``Random seed`` in both ``Monte_Carlo_Analysis`` and
  ``Optimization_Analysis``.
- Since the input file contains an ``Optimization_Analysis`` table, the base case is optimized as well
  (see :doc:`analysis/Optimization_Analysis`).
- Each optimization requires many model evaluations (with the default settings, about 1000 for three
  parameters). The run time can be reduced with ``Population size``. ``Maximum iterations`` limits it
  as well, but samples which reach the limit are excluded.
  ``plot_colored_scatter`` performs one optimization per grid point, so ``grid_points`` should be
  small.

Results file
============

``Output File`` is a NumPy ``.npz`` file (NumPy appends the suffix ``.npz`` if it is missing)
containing the following arrays:

- ``results``: one row per sample, containing the parameter values and, in the last column, the
  dependent variable (the ``results`` attribute).
- ``dependent_variable``: label of the dependent variable (``Name / Unit``).
- ``names``, ``paths``, ``types`` and ``value_ranges``: name, path, type and value range of the
  parameter in each column of ``results``.
- ``optimized_names``, ``optimized_paths``, ``optimized_value_ranges`` and
  ``optimization_direction``: only with ``Optimize at every point``. Names, paths and bounds of the
  optimized parameters, whose values are the columns of ``results`` between the varied parameters
  and the dependent variable, and the direction of the optimization.
- ``random_seed`` (seed with which the samples were drawn), ``input_file``, ``timestamp`` (time of
  saving), ``pyH2A_version`` and ``numpy_version``.

The file can be read with :func:`numpy.load`:

.. code-block:: Python

	import numpy as np

	with np.load('Monte_Carlo_Output.npz') as data:
	    results = data['results']
	    names = data['names']

Analyzing saved results
=======================

To analyze saved results again (e.g. with a different target range or different plots) without
evaluating the model, replace ``Output File`` by ``Input File``:

.. code-block:: markdown

	# Monte_Carlo_Analysis

	Name | Value
	--- | ---
	Samples | 10000
	Input File | Monte_Carlo_Output.npz

The parameters of the parameters table are matched with the columns of the results file by their
``Parameter path``. Hence, parameters can be renamed and reordered: their names are used for labels
and their order in the table determines the order in plots (e.g. x axis, y axis and color in
``plot_colored_scatter``). Type and value range of each parameter, and the label of the dependent
variable, have to be the same as in the results file, and each column of the results file has to
be matched, otherwise an error is raised. The same applies to ``Optimize at every point`` with the
direction, paths and bounds of the optimization.

Target range and development distance
=====================================

After the simulation (or after reading the results), the samples whose dependent variable is
within the target range (bounds included) are selected (``target_range_data`` attribute).

For each of these samples, the *development distance* is calculated
(:func:`~pyH2A.Analysis.Monte_Carlo_Analysis.calculate_distance`): each parameter is normalized
so that its reference (base) value is 0 and its limit value is 1, and the distance from the
reference (cityblock metric by default) is divided by the number of parameters. A development
distance of 0 therefore corresponds to the base case and a distance of 1 to all parameters being at
their limits. The distribution of the distances shows how much the parameters have to improve,
in combination, to reach the target range. The development distance of all samples and its
relationship with the dependent variable (smoothed with a Savitzky-Golay filter) are calculated as
well.

Plots
=====

Plots are requested in a ``Methods - Monte_Carlo_Analysis`` table, with keyword arguments given as
Python dictionary (``save``, ``show``, ``pdf``, ``dpi`` etc. are passed to
:class:`~pyH2A.Utilities.output_utilities.Figure_Lean`). Figures are saved in the output directory.

.. code-block:: markdown

	# Methods - Monte_Carlo_Analysis

	Name | Method Name | Arguments
	--- | --- | ---
	Colored scatter | plot_colored_scatter | {'save': True, 'grid_points': 15}
	Colored scatter 3D | plot_colored_scatter_3D | {'save': True}
	Distance histogram | plot_distance_histogram | {'save': True}
	Distance response relationship | plot_distance_response_relationship | {'save': True}

- :meth:`~pyH2A.Analysis.Monte_Carlo_Analysis.Monte_Carlo_Analysis.plot_colored_scatter`:
  samples within the target range (first parameter on the x axis, second on the y axis, third as
  color). The shaded region shows where the dependent variable is below the upper bound of the
  target range when the other parameters are at their limits, evaluated on a grid of
  ``grid_points`` x ``grid_points`` model evaluations. Requires at least three parameters.
- :meth:`~pyH2A.Analysis.Monte_Carlo_Analysis.Monte_Carlo_Analysis.plot_colored_scatter_3D`:
  three-dimensional version (fourth parameter on the z axis). Requires at least four parameters.
- :meth:`~pyH2A.Analysis.Monte_Carlo_Analysis.Monte_Carlo_Analysis.plot_distance_histogram`:
  histogram of the development distances of the samples within the target range, with a fitted
  normal distribution and a table of the parameters (base and limit values).
- :meth:`~pyH2A.Analysis.Monte_Carlo_Analysis.Monte_Carlo_Analysis.plot_distance_response_relationship`:
  dependent variable of all samples against their development distance, with the smoothed trend and
  the target range.

Axis labels and titles use the name and unit of the dependent variable.

Accessing results in Python
===========================

.. code-block:: Python

	from pyH2A.run_pyH2A import pyH2A

	result = pyH2A('input.md', '.')
	monte_carlo = result.meta_modules['Monte_Carlo_Analysis']['Module']

	monte_carlo.results              # parameter values and dependent variable of each sample
	monte_carlo.target_range_data    # samples within the target range
	monte_carlo.distances            # their development distances
	monte_carlo.parameters           # parameter information (path, value range, reference, limit, column)

The analysis can also be run without the base case and the plots:

.. code-block:: Python

	from pyH2A.Analysis.Monte_Carlo_Analysis import Monte_Carlo_Analysis

	if __name__ == '__main__':
	    monte_carlo = Monte_Carlo_Analysis('input.md')

Unused inputs of the model (e.g. misspelled columns) are only reported by the base case, so this does not
print warnings for them. The same applies to the other analysis modules.

In a Python script, the ``if __name__ == '__main__':`` line is required for both examples. The model is
evaluated in parallel processes, which import the script again on Windows, macOS and, from Python 3.14,
Linux. Without this line, a ``RuntimeError`` is raised.
