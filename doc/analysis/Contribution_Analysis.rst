Contribution_Analysis
=====================

The contribution analysis shows how a result of the model is composed of its individual contributions.
The same plot is used for cost and LCA breakdowns:

.. code-block:: markdown

	# Contribution_Analysis

	Name | Path to contributions | Contributions unit
	--- | --- | ---
	Levelized cost | Dependent Variables > Levelized cost contributions > Value | USD/kg[H2]
	Direct capital costs | Direct Capital Cost > Contributions > Value | USD
	Replacement costs | Replacement > Contributions > Value | USD
	Global warming potential (GWP100) | Dependent Variables > Climate change: fossil - Global warming potential (GWP100) > Contributions | kg[$CO_{2}$-Eq]/kg[H2]

	# Methods - Contribution_Analysis

	Name | Method Name | Arguments
	--- | --- | ---
	Contribution plot | contribution_plot | {'save': True}

Each row of the ``Contribution_Analysis`` table declares the path to the contributions of one result and
the unit in which they are shown. The row name is used as the axis label. ``contribution_plot`` creates
one plot per row and appends the row name to its file name.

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

Yearly costs are summed over all years.

The contributions to a life cycle impact are the rows of the ``LCA - ...`` tables, each including its
complete supply chain. ``Direct impacts`` are caused by the elementary flows of the foreground process
itself.

.. automodule:: pyH2A.Analysis.Contribution_Analysis
    :members:
