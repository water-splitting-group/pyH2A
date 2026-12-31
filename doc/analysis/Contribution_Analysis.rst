Contribution_Analysis
=====================

The contribution analysis shows how a result of the model is composed of its individual contributions.
The same plot is used for cost and LCA breakdowns:

.. code-block:: markdown

	# Contribution_Analysis

	Name | Path to contributions | Contributions unit
	--- | --- | ---
	Levelized cost | Dependent Variables > Levelized cost contributions > Value | USD/kg[H2]

	# Methods - Contribution_Analysis

	Name | Method Name | Arguments
	--- | --- | ---
	Contribution plot | contribution_plot | {'save': True}

The ``Contribution_Analysis`` table contains exactly one row, with the path to the contributions and the
unit in which they are shown. The row name is used as the axis label. Breakdowns of different results
require separate input files, which can merge the same base file (``Input files to merge``).

.. list-table::
   :header-rows: 1

   * - Breakdown
     - Path
   * - Levelized cost
     - ``Dependent Variables > Levelized cost contributions > Value``
   * - Summed table group
     - ``<table group> > Contributions > Value``, e.g. ``Direct Capital Cost > Contributions > Value``
   * - Replacement costs
     - ``Replacement > Contributions > Value`` (without consumables)
   * - Consumables, such as catalyst refills
     - ``Other Variable Operating Cost > Contributions > Value``
   * - Life cycle impact
     - ``Dependent Variables > <impact name> > Contributions``

For a life cycle impact, the row is for example:

.. code-block:: markdown

	Global warming potential (GWP100) | Dependent Variables > Climate change: fossil - Global warming potential (GWP100) > Contributions | kg[$CO_{2}$-Eq]/kg[H2]

Costs are always sums over the whole plant lifetime, as they enter the discounted cash flow analysis. They
include price level corrections, the inflation of the year in which they occur and the fraction of
operating costs during start-up, but are not discounted. Direct and indirect capital costs are the sum of
the equity-financed capital and the principal payment, interest is not included. Costs which are not part
of a table group (land, labor and ``Utilities``) are not shown in these breakdowns, but are included in the
levelized cost breakdown.

The contributions to a life cycle impact are the rows of the ``LCA - ...`` tables, each including its
complete supply chain. ``Direct impacts`` are caused by the elementary flows of the foreground process
itself.

Inputs of an LCA component
--------------------------

A single entry of an LCA table can be broken down further, to show what its impact is caused by. The
entry is specified in the optional ``LCA component`` column, as the name of its table and row:

.. code-block:: markdown

	# Contribution_Analysis

	Name | Path to contributions | Contributions unit | LCA component
	--- | --- | --- | ---
	GWP100 of electrolysis stacks | Dependent Variables > Climate change: fossil - Global warming potential (GWP100) > Contributions | kg[$CO_{2}$-Eq]/kg[H2] | LCA - Electrolysis > Electrolysis stacks (lifetime)

``Path to contributions`` still selects the impact. The plot shows the inputs of the process which
produces the component, each including its complete supply chain, and the ``Direct impacts`` of this
process itself. The 10 largest contributions are listed, all others are summed as ``Other inputs``.

Components from ecoinvent are often supplied by a "market" process, whose main input is the same product
from different producers. All processes which supply the same product are treated as one, so that the
inputs of the actual production are shown.

The names of inputs can be long. The argument ``left`` of ``contribution_plot`` (e.g. ``{'left': 0.5}``)
increases the space for them.

.. automodule:: pyH2A.Analysis.Contribution_Analysis
    :members:
