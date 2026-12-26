Sensitivity_Analysis
====================

The sensitivity analysis changes one parameter at a time and evaluates how a dependent variable
(e.g. the levelized cost or a life cycle impact) responds. It uses the same input structure as the
Monte Carlo analysis (see :doc:`../monte_carlo_guide`):

.. code-block:: markdown

	# Dependent variable

	Name | Path to variable | Variable unit
	--- | --- | ---
	Levelized cost | Dependent Variables > Levelized cost > Value | USD/kg[H2]

	# Sensitivity_Analysis

	Name | Value
	--- | ---
	Output File | Sensitivity_Output.txt

	# Parameters - Sensitivity_Analysis

	Name | Parameter path | Type | Values
	--- | --- | --- | ---
	PV efficiency / - | Photovoltaic > Efficiency > Value | value | 18%; 30%
	Battery energy density / kWh/kg[battery] | Battery > Energy density > Value | factor | 0.75; 1.5

	# Methods - Sensitivity_Analysis

	Name | Method Name | Arguments
	--- | --- | ---
	Sensitivity box plot | sensitivity_box_plot | {'save': True}

If a value in ``Values`` is given in percent, all values of the parameter are shown as percentages in
the plot. Factors are marked with an "x".

``Output File`` is optional. It is a text file with Markdown tables, containing the base case, the
values of each parameter with the corresponding values of the dependent variable, and metadata.

.. automodule:: pyH2A.Analysis.Sensitivity_Analysis
    :members:
