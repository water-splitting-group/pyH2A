# Changelog

User-visible changes to pyH2A. Versions follow [PEP 440](https://peps.python.org/pep-0440/).

## Unreleased

### Added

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
- `Capital_Cost_Plugin` returns `Depreciable Capital Costs > Annual debt`, the debt-financed capital spent in each year, which `Discounted_Cash_Flow_Plugin` now requires.

### Changed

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
- **Breaking:** the fractions in the `Construction` table must sum to 100%. Other sums raise a `ValueError` instead of giving a wrong levelized cost.
- **Breaking:** `Reference year`, `Basis year` and `Current year for capital costs` must be covered by the price indices, which currently means 1992 to 2016. Other years raise a `ValueError`. Previously, the prices of the nearest available year were used without a message.
- **Breaking:** Replacements at least once per year (e.g. PEC cells) and all catalyst refills of `Photocatalytic_Plugin` are variable operating costs instead of investments. They are deducted from tax in the year they are paid, reduced during start-up and follow the chemical price index. The first fill remains a direct capital cost. `Photocatalytic_Plugin` no longer returns `Planned Replacement > Planned replacement catalyst`.
- **Breaking:** All other planned replacements are depreciated over their replacement interval, but not longer than 7 years, and unplanned replacements over 7 years, as in the H2A rules. Previously, the depreciation schedule of the initial capital was used. `Replacement_Plugin` returns `Replacement > Depreciation charge`, which `Discounted_Cash_Flow_Plugin` now requires.

### Fixed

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
- Other variable operating costs are now corrected for the inflation between reference year and start-up year, like all other costs. This raises the levelized cost of models with other variable operating costs.
- Planned replacements with an interval equal to or longer than the plant life are no longer charged in the last year of operation.
- With several construction years, debt is now drawn as capital is spent, at the prices of that year, and interest is only paid on the debt drawn so far. Before, the whole debt was drawn at the prices of the first year.
- Property tax in the PEC and photocatalytic input files is no longer inflated twice. Own input files should refer to `Total Capital Costs > Total > Value` instead of `Total Capital Costs > Inflated > Value` in `Other Fixed Operating Costs`, because `Other_Fixed_Operating_Cost_Plugin` applies the inflator.
- Refills of consumables within the first year of operation are no longer missing from the costs.
- Interest is paid at the end of each year on the debt outstanding at its start, so that it is paid 20 times in 20 years of operation. Before, an additional payment was charged in the year in which the debt is drawn. This lowers the levelized cost.

### Removed

- **Breaking:** `Waterfall_Analysis`.
- **Breaking:** `plot_complete_histogram` and `plot_target_parameters_by_distance` of `Monte_Carlo_Analysis`.
- **Breaking:** `discounted_cash_flow_function()`, `discounted_cash_flow_function_1D()` and `process_table()`.
