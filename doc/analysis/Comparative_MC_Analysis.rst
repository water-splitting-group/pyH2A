Comparative_MC_Analysis
=======================

The comparative Monte Carlo analysis shows the Monte Carlo results of different models in the same
plots. Each model has its own input file with a Monte Carlo analysis (see
:doc:`../monte_carlo_guide`):

.. code-block:: markdown

	# Comparative_MC_Analysis

	Name | Value | Image
	--- | --- | ---
	PV + E | ./PV_E_Monte_Carlo.md | pyH2A.Other~PV_E_Clipart.png
	PV + E + Battery | ./PV_E_Battery_Monte_Carlo.md |

	# Methods - Comparative_MC_Analysis

	Name | Method Name | Arguments
	--- | --- | ---
	Distance histogram | plot_comparative_distance_histogram | {'save': True}
	Distance response relationship | plot_comparative_distance_response_relationship | {'save': True}
	Combined distance | plot_combined_distance | {'save': True}

The dependent variable (e.g. the levelized cost or a life cycle impact) and its target range have to be
the same for all models. The name and color of a model are read from the ``Display Parameters`` table
in its input file. ``Image`` is optional.

If the ``Monte_Carlo_Analysis`` table of a model contains an ``Input File``, its saved results are read
instead of performing the simulation again.

.. automodule:: pyH2A.Analysis.Comparative_MC_Analysis
    :members:
