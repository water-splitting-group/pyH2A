Optimization_Analysis
=====================

The optimization analysis finds the parameter values which minimize or maximize a dependent
variable (e.g. the levelized cost or a life cycle impact). It uses the same input structure as the
Monte Carlo analysis (see :doc:`../monte_carlo_guide`):

.. code-block:: markdown

	# Dependent variable

	Name | Path to variable | Variable unit
	--- | --- | ---
	Levelized cost | Dependent Variables > Levelized cost > Value | USD/kg[H2]

	# Optimization_Analysis

	Name | Value
	--- | ---
	Direction | minimize
	Population size | 15
	Maximum iterations | 1000
	Convergence tolerance | 0.01
	Random seed | 2026
	Output File | Optimization_Output.txt

	# Parameters - Optimization_Analysis

	Name | Parameter path | Values
	--- | --- | ---
	Photovoltaic nominal power / MW | Photovoltaic > Nominal power > Value | 500; 3000
	Battery design capacity / MWh | Battery > Design capacity > Value | 300; 4000

Only ``Direction`` is required in the ``Optimization_Analysis`` table. ``Population size`` and
``Maximum iterations`` control the run time: each iteration evaluates the model about
``Population size`` x number of parameters times. The optimizer stops when the standard deviation of
the results of all candidates is below ``Convergence tolerance`` x their mean (0.01 by default). If
the result hardly changes around the optimum, a smaller tolerance (e.g. ``1e-6``) gives a more precise
optimum, but takes more iterations. ``Random seed`` makes the results reproducible on the same
computer. Rounding differences between processors can shift the optimum slightly.
``Values`` contains the bounds of each parameter.

``Output File`` is a text file with Markdown tables, containing the optimal result, the result of the
base case, the optimal parameters with their bounds and base values, and metadata.

.. automodule:: pyH2A.Analysis.Optimization_Analysis
    :members:
