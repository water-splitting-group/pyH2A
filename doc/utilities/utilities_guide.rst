Utilities Guide
===============

convert_input_to_dictionary
---------------------------

What is this method?
~~~~~~~~~~~~~~~~~~~~

``convert_input_to_dictionary`` is a utility function that reads a Markdown
input file and converts it into a nested Python dictionary used by pyH2A.


Why do we need it?
~~~~~~~~~~~~~~~~~~

This function is the entry point for turning user-facing text input (md file) into a
machine-usable configuration object and merge additional input files.


How does it work?
~~~~~~~~~~~~~~~~~

At a high level, the method performs these steps:

1. The input file passed as the ``file`` argument is read and converted into a nested Python dictionary.
2. This input file can contain a table named ``Input files to merge`` that references additional input files.
3. Each referenced input file is also read and converted into a Python dictionary.
4. The dictionaries are then merged according to the following priority rules:

   - The input file passed as the ``file`` argument has the highest priority.
   - Referenced input files have lower priority than the file that references them.
   - Within the ``Input files to merge`` table, the number in the first column sets the priority: the lowest number has the highest priority (``1`` highest, ``2`` second highest, and so on).

5. When the same value is defined in multiple files, the value from the higher-priority input overrides the value from the lower-priority input.

	Recursive references are not supported; referenced input files must not themselves contain ``Input files to merge`` tables. Finally, if ``merge_default=True``, 
	the default input file is also merged. The default file always has the lowest priority, meaning that any values defined in the main input file or in referenced input files will override the default values.


Method signature
~~~~~~~~~~~~~~~~

.. code-block:: python

	convert_input_to_dictionary(
		 file,
		 default='pyH2A.Config~Defaults.md',
		 merge_default=True,
	)


Parameters
~~~~~~~~~~

``file``
	Path to the main input file.

``default``
	Path to the default input file. This can be a package-style path such as ``pyH2A.Config~Defaults.md``.

``merge_default``
	If ``True``, merge defaults first, then override with main input values.


Return value
~~~~~~~~~~~~

Returns a nested ``dict`` containing all merged input data.


How to use it
~~~~~~~~~~~~~

Basic usage:

.. code-block:: python

	from pyH2A.Utilities.input_modification import convert_input_to_dictionary

	inp = convert_input_to_dictionary('data/PV_E/Base/file_name.md')


Without merging default values:

.. code-block:: python

	from pyH2A.Utilities.input_modification import convert_input_to_dictionary

	inp = convert_input_to_dictionary(
		 'data/PV_E/Base/file_name.md',
		 merge_default=False,
	)


With a custom defaults file:

.. code-block:: python

	from pyH2A.Utilities.input_modification import convert_input_to_dictionary

	inp = convert_input_to_dictionary(
		 file='data/PV_E/Base/file_name.md',
		 default='data/custom_defaults.md',
		 merge_default=True,
	)


Input file specification
~~~~~~~~~~~~~~~~~~~~~~~~

The parser expects Markdown-style tables in this pattern:

.. code-block:: text

	# Table Name

	Name | Value | Unit
	--- | --- | ---
	Temperature | 300 | K
	Pressure | 5 | bar

Key format rules:

1. Section titles are Markdown headings (``# Table Name``).
2. Each section is a table.
3. The first column becomes the middle key in the nested dictionary.
4. Remaining columns become leaf keys (for example, ``Value``, ``Unit``).


Input files to merge table format
~~~~~~~~~~~~~~~~~~~~~~~~~~~~

To merge additional files, include this table in your main input file:

.. code-block:: text

	# Input files to merge

	Priority (lowest number means highest priority) | Value
	--- | ---
	1 | ./override_level_1.md
	2 | ./override_level_2.md

The first column holds the priority of each file as an integer. As its header states, the
lowest number has the highest priority: ``1`` is the highest priority, ``2`` the second highest,
and so on. The rows can be listed in any order, but each priority number must be unique.

Merge priority (high to low) for this example:
1. Main input file
2. ``override_level_1.md`` (priority ``1``).
3. ``override_level_2.md`` (priority ``2``).
4. Default file


Practical example
~~~~~~~~~~~~~~~~~

.. code-block:: python

	from pyH2A.Utilities.input_modification import convert_input_to_dictionary

	inp = convert_input_to_dictionary('base_input.md', merge_default=False)

	# Access parsed and merged values
	temperature = inp['Process']['Temperature']['Value']
	pressure = inp['Process']['Pressure']['Value']

	print('Temperature:', temperature)
	print('Pressure:', pressure)


When to use this method
~~~~~~~~~~~~~~~~~~~~~~~

Use ``convert_input_to_dictionary`` when:

1. You want to convert pyH2A Markdown inputs into Python Dictionaries.
2. You need default + case-specific overrides.
3. You want to manage multiple layers of input files with clear priority rules.