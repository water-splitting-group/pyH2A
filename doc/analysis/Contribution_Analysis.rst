Contribution_Analysis
=====================

The contribution analysis shows how a result of the model is composed of its individual contributions.
The same plot is used for cost and LCA breakdowns:

.. code-block:: markdown

	# Contribution_Analysis

	# Methods - Contribution_Analysis

	Name | Method Name | Arguments
	--- | --- | ---
	Levelized cost | contribution_plot | {'path': 'Dependent Variables > Levelized cost contributions > Value', 'name': 'Levelized_Cost', 'save': True}
	Global warming potential | contribution_plot | {'path': 'Dependent Variables > Climate change: fossil - Global warming potential (GWP100) > Contributions', 'unit': 'g[$CO_{2}$-Eq]/kg[H2]', 'name': 'Global_Warming_Potential', 'save': True}

Each row creates one plot. ``path`` selects the contributions:

.. list-table::
   :header-rows: 1

   * - Breakdown
     - Path
   * - Levelized cost
     - ``Dependent Variables > Levelized cost contributions > Value``
   * - Summed table group
     - ``<table group> > Contributions > Value``, e.g. ``Direct Capital Cost > Contributions > Value``
   * - Replacement costs
     - ``Replacement > Contributions > Value``
   * - Life cycle impact
     - ``Dependent Variables > <impact name> > Contributions``

``unit`` is optional, by default the unit of the total is used. Yearly costs are summed over all years.
``name`` is the file name of the plot, so it has to be different for each row.

The contributions to a life cycle impact are the rows of the ``LCA - ...`` tables, each including its
complete supply chain. ``Direct impacts`` are caused by the elementary flows of the foreground process
itself.

.. automodule:: pyH2A.Analysis.Contribution_Analysis
    :members:
