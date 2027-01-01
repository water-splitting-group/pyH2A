# Changelog

User-visible changes to pyH2A. Versions follow [PEP 440](https://peps.python.org/pep-0440/).

## Unreleased

### Added

- Every run writes an output file (`<input file>_output.json`) with the results, the complete `dcf.inp`, the results of the analysis modules and a description of the run. Large arrays are stored in `<input file>_output_arrays.npz`. A run which fails after reading the input file also writes it. `load_output()` reads both files, and `pyH2A(..., save_output = False)` switches the output off.
- The output file contains the log of the run and its warnings, including the location of the input they refer to.
- Analysis modules have a `get_output()` method, which returns their results for the output file.
- `Monte_Carlo_Analysis`: optional `Random seed` for reproducible samples.
- `Monte_Carlo_Analysis`: `grid_points` sets the resolution of the target region in `plot_colored_scatter`.
- `Monte_Carlo_Analysis`: with `Optimize at every point`, the parameters of `Optimization_Analysis` are optimized for every sample. A text file reports the number of successful optimizations and model evaluations.
- Monte Carlo analysis guide in the documentation.
- `Sensitivity_Analysis`: the dependent variable is read from the `Dependent variable` table, and an optional `Output File` saves the results.
- `Optimization_Analysis`: minimizes or maximizes any dependent variable, saves its results in an optional `Output File`, and has the optional settings `Population size`, `Maximum iterations`, `Convergence tolerance` and `Random seed`.
- `Contribution_Analysis`: a single LCA component (optional column `LCA component`, e.g. `LCA - Electrolysis > Electrolysis stacks (lifetime)`) can be broken down into the inputs of its production.
- `Contribution_Analysis`: life cycle impacts can be broken down into the contributions of the individual LCA components. `LCA_Plugin` only calculates them for this analysis (or on request, with `insert_contributions()`), and stores them under `Dependent Variables > <impact name> > Contributions`.
- The input resolver supports optional columns (`'optional': True` in the specification of a column).
- Analysis modules print a warning for entries in their tables which are not read, e.g. because of a misspelled column name.

### Changed

- Messages and warnings use the standard `logging` module (logger `pyH2A`) instead of `print()`. They are still printed to the console.
- Warnings in the repeated evaluations of `Monte_Carlo_Analysis`, `Sensitivity_Analysis` and `Optimization_Analysis` are shown once with their number.
- `print_info = True` prints and logs the values which plugins insert. Previously, it had no effect for most of them.
- **Breaking:** `Monte_Carlo_Analysis` saves its results as a NumPy `.npz` file. Results files in the previous text format can no longer be read.
- **Breaking:** Parameters in a Monte Carlo results file are matched by `Parameter path`, which replaces `File index`.
- **Breaking:** `Monte_Carlo_Analysis.target_price_2D_region()` is now `target_range_2D_region()` and returns its result instead of storing it as an attribute.
- **Breaking:** `Monte_Carlo_Analysis`: `plot_distance_cost_relationship` is now `plot_distance_response_relationship`, and the attributes `target_price_range` and `target_price_data` are now `target_range` and `target_range_data`.
- **Breaking:** `Comparative_MC_Analysis`: `plot_comparative_distance_cost_relationship` is now `plot_comparative_distance_response_relationship`, and the attribute `target_price_range` is now `target_range`.
- **Breaking:** `Development_Distance_Time_Analysis`: `plot_distance_cost_relationship` is now `plot_distance_response_relationship`. Arguments and attributes of the asymptotic model start with `asymptotic` instead of `expo`.
- **Breaking:** Multiple paths in a cell are separated by `*` instead of `;`.
- **Breaking:** The multiplier of a value is always read from the path column with the matching name (`Path` for `Value`, `Usage_Path` for `Usage_Value`). The `path` entry in the `input_dict` of a plugin is no longer used.
- **Breaking:** Invalid paths raise an error instead of being replaced by 1. The same applies to text in a path column (e.g. `-`), except for empty cells, `None`, `nan` and `N/A`.
- **Breaking:** `process_input()`, `process_cell()`, `process_path()`, `parse_path_with_unit()`, `parse_parameter_to_array()`, `identify_bottom_keys()` and `create_quantity_from_user_input_and_insert()` are now in `pyH2A.Utilities.IO.input_processing` instead of `pyH2A.Utilities.input_modification`. The arguments of `process_input()`, `process_cell()` and `parse_parameter_to_array()` have changed.
- **Breaking:** The `add_processed` entry in the `output_dict` of a plugin is no longer supported.
- **Breaking:** The `Processed` entry of a row is the set of its processed columns instead of `'Yes'`.
- **Breaking:** The reference of analysis parameters of type `factor` is a factor of 1. `Base` and `Reference` are rejected for them.
- **Breaking:** The parameters of `Sensitivity_Analysis` are specified in a `Parameters - Sensitivity_Analysis` table with the columns `Parameter path`, `Type` and `Values`. The display name is the row name instead of a `Name` column.
- **Breaking:** The parameters of `Optimization_Analysis` are specified with the columns `Parameter path` and `Values` (previously `Bounds`), and `Direction` is required.
- **Breaking:** `Cost_Contributions_Analysis` is now `Contribution_Analysis`, and `cost_breakdown_plot` is now `contribution_plot`. The path and unit of the contributions are declared in the `Contribution_Analysis` table with the columns `Path to contributions` and `Contributions unit`, which replace the arguments `plugin` and `plugin_property`. The table contains one row, so that each breakdown has its own input file.
- **Breaking:** `constants.py` is now in `pyH2A.Config` instead of `pyH2A.Utilities`.
- `Output File` is optional in `Monte_Carlo_Analysis`.
- Unprocessed inputs are reported per column instead of per row. A warning is also printed for path columns which are not used, since there is no value column with the matching name. Units and paths are only exempted if the column is named `Unit` or `Path` or ends with `_Unit` or `_Path`, so that misspelled names (e.g. `Cost Path`) are reported.
- Unprocessed inputs are only reported once for the base case instead of for every evaluation of the model by an analysis module. `Comparative_MC_Analysis` reports them for each of its models.
- Analysis modules check that the folder of the `Output File` exists before the model is evaluated.
- `Optimization_Analysis` prints a warning if the optimization did not complete successfully.
- Parameter values which are specified in percent are shown as percentages in the sensitivity plot and the Monte Carlo parameter table. Factors are marked with an "x".
- `LCA component`, `Image` and the `Display Parameters` table are checked by the input resolver, so that an entry which is not a text raises an error.
- **Breaking:** the `Contributions` of capital, replacement and operating costs are totals over the plant lifetime as they enter the cash flow, including inflation and the start-up fraction. Previously, they were the uninflated costs from the input file, and operating costs were those of a single year. The levelized cost is not affected.
- `Monte_Carlo_Analysis`, `Sensitivity_Analysis` and `Optimization_Analysis` raise an error if the same parameter is listed twice.
- Monte Carlo plots are labelled with the name and unit of the dependent variable.

### Fixed

<<<<<<< HEAD
=======
- Output files and figures are named after the full name of the input file, also if it contains a dot. Before, `Model.v1.md` and `Model.v2.md` overwrote the figures of each other.
>>>>>>> chore/ruff-check-in-ci
- The multiplier of a value (path column) is only applied once if the value is read through several paths. Previously, it was applied again at every read, so that results of affected models change.
- Analysis parameters accept a percentage which equals the base value except for rounding errors (e.g. `12.3%` for a base value of `0.123`).
- `Replacement > Contributions` no longer includes unplanned replacement costs for the construction years. The levelized cost was not affected.
- `Sensitivity_Analysis` and `Optimization_Analysis` work with the current model structure again.
- `Contribution_Analysis` (previously `Cost_Contributions_Analysis`) works with the current model structure again.
- `Monte_Carlo_Analysis` saves and reads results, evaluates the target range and creates its plots again.
- The Monte Carlo target range includes exactly the samples within its bounds, and an error is raised if there are none.
- Monte Carlo analyses with few samples no longer fail when the results are smoothed.
- `Comparative_MC_Analysis` and `Development_Distance_Time_Analysis` work with the current model structure again, for any dependent variable. `Comparative_MC_Analysis` raises an error if the models have different dependent variables or target ranges.
- `Monte_Carlo_Analysis` checks the value ranges before the simulation instead of afterwards.
- The target region in `plot_colored_scatter` includes negative values of the dependent variable.
- The `Dependent variable` table no longer causes a warning about unprocessed values.
- `Discounted_Cash_Flow_Plugin` no longer warns about a non-zero NPV because of rounding errors in large plants. The limit is now relative to the revenue.
- `Contribution_Analysis` no longer causes warnings about an almost singular matrix on macOS if an LCA component is broken down into its inputs. The results were not affected.

### Removed

- **Breaking:** the example input files (`pyH2A.Example`), which no longer worked with the current model structure.
- **Breaking:** the artwork (`pyH2A.Other`) is no longer part of the package. It is in the `Graphics` folder of the repository. Input files which show an image have to refer to it by its file path, e.g. `Graphics/PV_E_Clipart.png` instead of `pyH2A.Other~PV_E_Clipart.png`.
- **Breaking:** `Waterfall_Analysis`.
- **Breaking:** `plot_complete_histogram` and `plot_target_parameters_by_distance` of `Monte_Carlo_Analysis`.
- **Breaking:** `discounted_cash_flow_function()`, `discounted_cash_flow_function_1D()` and `process_table()`.
