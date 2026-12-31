Development_Distance_Time_Analysis
==================================

This analysis relates the development distance of the Monte Carlo analysis to time. It calculates the
development distance of historical parameter values and extrapolates it with a linear and an asymptotic
model. The input file has to contain a Monte Carlo analysis as well (see :doc:`../monte_carlo_guide`):

.. code-block:: markdown

	# Development_Distance_Time_Analysis

	Name | Value
	--- | ---
	Input File | ./PV_E_Historical_Data.csv
	Log Normalization | True
	Base Year | 2020
	Extrapolation Limit Year | 2060

	# Methods - Development_Distance_Time_Analysis

	Name | Method Name | Arguments
	--- | --- | ---
	Distance histogram | plot_distance_histogram | {'save': True}
	Distance response relationship | plot_distance_response_relationship | {'save': True}
	Distance time relationship | plot_distance_time_relationship | {'save': True}

``Input File`` is a tab separated text file. The first column contains the years. The other columns have
the same names as the parameters in the ``Parameters - Monte_Carlo_Analysis`` table and contain their
historical values. ``Base Year`` is the year which corresponds to the base values of the parameters.

``Monte_Carlo_Analysis`` and ``Development_Distance_Time_Analysis`` each perform the Monte Carlo simulation.
To avoid the second simulation, save the results first and read them with ``Input File`` in the
``Monte_Carlo_Analysis`` table. Otherwise, specify a ``Random seed``, so that both use the same samples.

.. automodule:: pyH2A.Analysis.Development_Distance_Time_Analysis
    :members:
