# Changelog

User-visible changes to pyH2A. Versions follow [PEP 440](https://peps.python.org/pep-0440/).

## Unreleased

### Added

- `Monte_Carlo_Analysis`: optional `Random seed` for reproducible samples.
- `Monte_Carlo_Analysis`: `plot_target_parameters_by_distance` shows the parameter values within the target range, and `grid_points` sets the resolution of the target region in `plot_colored_scatter`.
- `Monte_Carlo_Analysis`: with `Optimize at every point`, the parameters of `Optimization_Analysis` are optimized for every sample. A text file reports the number of successful optimizations and model evaluations.
- Monte Carlo analysis guide in the documentation.
- `Sensitivity_Analysis`: the dependent variable is read from the `Dependent variable` table, and an optional `Output File` saves the results.
- `Optimization_Analysis`: minimizes or maximizes any dependent variable, saves its results in an optional `Output File`, and has the optional settings `Population size`, `Maximum iterations` and `Random seed`.

### Changed

- **Breaking:** `Monte_Carlo_Analysis` saves its results as a NumPy `.npz` file. Results files in the previous text format can no longer be read.
- **Breaking:** Parameters in a Monte Carlo results file are matched by `Parameter path`, which replaces `File index`.
- **Breaking:** `Monte_Carlo_Analysis.target_price_2D_region()` returns its result instead of storing it as an attribute.
- **Breaking:** The reference of analysis parameters of type `factor` is a factor of 1. `Base` and `Reference` are rejected for them.
- **Breaking:** The parameters of `Sensitivity_Analysis` are specified in a `Parameters - Sensitivity_Analysis` table with the columns `Parameter path`, `Type` and `Values`. The display name is the row name instead of a `Name` column.
- **Breaking:** The parameters of `Optimization_Analysis` are specified with the columns `Parameter path` and `Values` (previously `Bounds`), and `Direction` is required.
- `Output File` is optional in `Monte_Carlo_Analysis`.
- Parameter values which are specified in percent are shown as percentages in the sensitivity plot and the Monte Carlo parameter table. Factors are marked with an "x".
- Monte Carlo plots are labelled with the name and unit of the dependent variable.

### Fixed

- `Sensitivity_Analysis` and `Optimization_Analysis` work with the current model structure again.
- `Monte_Carlo_Analysis` saves and reads results, evaluates the target range and creates its plots again.
- The Monte Carlo target range includes exactly the samples within its bounds, and an error is raised if there are none.
- Monte Carlo analyses with few samples no longer fail when the results are smoothed.
- The `Dependent variable` table no longer causes a warning about unprocessed values.
