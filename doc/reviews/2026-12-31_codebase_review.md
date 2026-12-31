# Critical review of pyH2A

| | |
| --- | --- |
| Date | 2026-12-31 |
| Reviewed code | `master` at `2af264b`, and `master` with the open pull requests #262 and #268 (`b0f6cad`) |
| Question | Which structural parts should change to make pyH2A more reliable, more usable and suitable for agents? |
| Earlier reviews checked | Codebase review of 2026-07-22 and section 2.2 of the agentic design plan of 2026-12-07 |

## 1. Summary

**The calculation core is in much better shape than in July. The weak point is now the input format:** pyH2A still accepts many wrong input files without a message and returns a plausible, wrong cost.

- **Most of the July review is resolved.** There is CI, 92% test coverage, a seeded and parallel Monte Carlo analysis, working analysis modules, and invalid paths raise an error.
- **Ten kinds of input problems still give a wrong result silently** (section 2). Two serious ones are in neither earlier review: the unit in a path is never compared with the unit of the row, and a scenario file silently inherits the multiplier of the base file.
- **After #262, costs in prices after 2016 or 2017 cannot be calculated at all**, because the index tables end there. Raising an error is right, but the tables now have to be extended.
- **Programs have no stable way to use pyH2A.** There is no public API, no `validate` command and no result object, so a user interface or agent has to import internal functions.
- **The planned work covers only part of the open findings.** Items 1, 7 and 10 should be adjusted before they are implemented, because they touch every plugin or every input file (section 5).

**The five most important recommendations:**

1. Make the parser strict (R1).
2. Check units through paths, and decide this together with the renaming of `Path` to `Multiplier`, so that input files only break once (R2).
3. Extend the price index tables or let users supply their own (R3).
4. Introduce a plugin base class before plugins are reused, moved or documented automatically (R4).
5. Add a small public API with `validate` and `run` (R5).

## 2. Input mistakes that pyH2A accepts silently

Each case is one edit to `src/tests/end_to_end/PV_E_Base_test.md`, run with #262 and #268. **The unmodified file gives 4.2402 USD/kg.** None of the runs printed a warning.

| # | Edit | Result (USD/kg) | Cause |
| --- | --- | --- | --- |
| S1 | `{Photovoltaic > Nominal power > Value, kW}` changed to `MW` in the PV cost row | **2.4448** | The unit in a path is only a conversion factor. It is not compared with the `Unit` column of the row. |
| S2 | A scenario file merges this file and sets `PV CAPEX` to 6,000,000 USD, without a `Path` column | **13,184** instead of 4.0408 | Files are merged cell by cell, so the row keeps the `Path` of the base file. |
| S3 | `0.0185` written as `0,0185` | **618.08** | `num()` removes every comma. `1.234,5` becomes 1.2345. |
| S4 | The table `Other Fixed Operating Costs` written with leading and trailing pipes, which is the usual Markdown format | **3.5967** | The table is read as empty. Since it is optional, its costs disappear. In a required table, the same format causes a misleading `KeyError`. |
| S5 | `USD` changed to `EUR` for the electrolyzer cost | **3.9644** | 1 EUR counts as 0.8 USD. The factor looks inverted. |
| S6 | A start-up time of 0.5 instead of 1 year | **4.1348** | The time is rounded to whole years. 0.5 becomes 0, and the reductions during start-up are ignored. #262 lists this as an open question. |
| S7 | A table called `Old values: Direct Capital Costs - PV` added, with 1,000,000 USD | **4.4483** | Table groups are found by substring (`table_group in key`). |
| S8 | A cost row of 5,000,000 USD whose name starts with `-` | **4.2402** instead of 5.2808 | Every line starting with `-` is taken for the separator, so the row is dropped. |
| S9 | A cost row listed twice, or a plugin listed twice in `Workflow` | 4.2402 | The last row replaces the earlier one. Only parameter tables of analysis modules are checked. |
| S10 | `nan` as a cost | **nan** | `num()` accepts `nan` and `inf`, and `nan` passes every bounds check. The command line reports success (exit code 0). |

Two related cases are also silent:

- **Values supplied by the user are overwritten by plugins without a message.** `insert()` can report this, but `output_inserter_function` always switches the report off.
- **A depreciation schedule of 12 years is calculated with 10 years** (4.0033 in both cases), because the nearest available table is used.

## 3. Status of the earlier findings

"Run" means that the finding was reproduced or refuted by running pyH2A, "code" that the code was read.

### 3.1 Codebase review of July 2026

| Section | Finding | Status | Evidence, and planned item that covers it |
| --- | --- | --- | --- |
| 2.1 | Global functional unit | Fixed | Code: `dcf.functional_unit` |
| 2.2 | Nested dictionary with string paths, no schema | **Open** | Partly mitigated: misspelled columns are now reported. R4 and R5 |
| 2.3 | Fragile Markdown parser | **Open** | Run: S3, S4, S8, S9. **The claim that Windows line endings break the parser is wrong:** a CRLF file gives the correct result. A file with a byte order mark fails with `UnboundLocalError`. |
| 2.4 | Package imports from the tests | Fixed | Code |
| 2.5 | Docstrings parsed as specifications | **Open** | Run: the docstring parser fails with `IndexError` for 13 of 23 plugins. Items 8 and 11 |
| 2.6 | LCA outside the plugin system | Fixed | Code: `LCA_Plugin` |
| 2.7 | Two sources of package metadata | Fixed | `setup.cfg` is gone. The version is still in two files (item 2). |
| 3.1 | `pyH2A generate` crashes | **Open** | Run: `AttributeError: … no attribute 'pre_workflow'`. Item 8 |
| 3.2 | Invalid references replaced by 1 | Fixed | Run: raises a `KeyError` with the location |
| 3.2, 4.4 | Warnings are printed, no logging | **Open** | Code. Item 3 |
| 3.3 | Monte Carlo analysis is sequential | Fixed | Runs in parallel processes |
| 3.4 | `assert` used to check inputs | **Mostly open** | Code: 6 left, in `Monte_Carlo_Analysis` (4), `Photocatalytic_Plugin` and `input_processing.py` |
| 3.5 | `eval()` in the unit parser | **Open** | Code: harmless today, and would disappear with R6 |
| 4.1 | No CI | Fixed | Only Python 3.14 on Linux is tested, see R8 |
| 4.2 | No linting, no type hints | **Partly open** | About 30% of the functions have type hints. Item 5 |
| 4.3 | Untested modules | Fixed | Run: 92% coverage. The command line has 0%, the template generation 36%. |
| 4.5 | Development tools as runtime dependencies | Fixed | `numba` is still a runtime dependency, but is not imported anywhere. |
| 4.6 | Build artifacts in git | Fixed | Code |
| 4.7 | No changelog or templates | Mostly fixed | A contribution guide is missing. |
| 5 | Monte Carlo analysis without a seed | Fixed | `Random seed` |
| 6 | Test plugins in the installed package | **Open** | Now five (`Test_Plugin_A` to `Test_Plugin_E`), see section 5 |
| 6 | No exception types of its own | **Open** | R5 |

### 3.2 Agentic design plan, section 2.2

| # | Finding | Status | Evidence, and planned item that covers it |
| --- | --- | --- | --- |
| G1 | `pyH2A generate` crashes | **Open** | Run. Item 8 |
| G2 | Analysis modules not migrated | Fixed | All six modules have end-to-end tests. |
| G3 | Plugins only load from the package | **Open** | Code: `import_plugin`. Item 1 covers plugins, but not analysis modules. |
| G4 | A mistyped path counts as 1 | Fixed | Run. There is no suggestion of the correct name yet. |
| G5 | Tables with sources cause warnings | **Open** | Run. Not planned, R7 |
| G6 | A table appended without an empty line merges into the previous one | **Partly open** | Run: with a line break before the new header, the table is read correctly. Without one, the header is lost and an unrelated `KeyError` follows. R1 |
| G7 | Cost indices end in 2016 or 2017 | **Changed** | Run: #262 raises an error instead of using the last year. R3 |
| G8 | EUR counts as 0.8 USD | **Open** | Run: S5. Not planned, R2 |
| G9 | Monte Carlo analysis without a seed | Fixed | |
| G10 | No machine-readable results | **Open** | Run. Item 3 |
| G11 | Decimal commas | **Open** | Run: S3. Not planned, R1 |
| G12 | Duplicate tables and rows | **Open** | Run: S9. Not planned, R1 |
| G13 | Warnings are printed | **Open** | Item 3 |
| G14 | CI only tests Python 3.14 | **Open, without a failure** | Run: all 352 tests pass on Python 3.9 and 3.11 on Linux. The call that needed Python 3.13 has a fallback. R8 |
| G15 | LCA cache depends on modification times | **Open** | Run: one test run in a fresh clone changes five tracked files. R9 |
| G16 | Outdated examples and documentation | **Open** | Run: all 15 input files in `Example` and `data` stop with a `KeyError` (one of them only contains default values). `guide.rst`, `default_settings.rst` and `utilities_guide.rst` describe removed features. Items 9 and 13 |

### 3.3 Other weaknesses in reading the input

All of these were reproduced by running pyH2A.

- **Units are compared as text.** `kg/kW/h` is rejected where `kg/kWh` is expected, and `m2*kg` cannot be converted to `kg*m2`. `kW*h` is not an energy.
- **`m 2` is accepted as a length of 1.02 m**, because the parts are joined without an operator.
- **Tables declared as optional are required in practice.** Without `Planned Replacement` or `Utilities`, the run stops with a `KeyError` that names no plugin. The same happens to `Grid Electricity` if there is a `Power Consumption` table.
- **Two paths which refer to each other** cause a `RecursionError`.
- **An input dictionary can only be used once.** `Discounted_Cash_Flow` changes it, and a second run stops with the misleading message `Expected int, but got float`.

## 4. New findings

Findings S1, S2, S4, S6, S7, S8 and S10 in section 2 are in neither earlier review. In addition:

| # | Finding | Evidence |
| --- | --- | --- |
| N1 | **The hour angle is wrong for locations far from Greenwich.** In `calculate_PV_power_ratio`, it is not limited to ±180°, so that some afternoon hours count as morning. For Daggett (117° W), a fixed module at an azimuth of 90° gets 153 instead of 182 W/m² (-16%). Modules facing north or south are not affected, and tracked modules at other azimuths by about 1%. One reference value changes, see R11. | Run, compared with the same function and a limited hour angle |
| N2 | **Array azimuths above 180° are rejected**, and the description does not say which direction 90° is. According to the code, it is west. | Run |
| N3 | **The electricity price in the PV+E test file is a placeholder** (10,000 USD/kWh). It accounts for 0.87 of the 4.24 USD/kg, so the main reference value mostly protects small shortfalls in the last year instead of the model. Also noted in #262 and issue #89. | Run: 3.3728 with 0.10 USD/kWh |
| N4 | **CI does not run for stacked pull requests**, since `ci.yml` only covers those into `master`. This currently applies to #268 and #270. | Code |
| N5 | **Integers are rejected in 14 entries** of the plugin specifications, which only allow `float`. For example, `Fraction of output that reaches gate` accepts `100%`, but not `1`. | Run |
| N6 | **Outputs are never checked for plausibility.** None of the 110 plugin outputs has bounds, and 152 of 188 inputs have no upper bound. This is why S3 passes with a yield of 185 kg/kWh, although the physical limit is about 0.025. | Run |
| N7 | **One invalid Monte Carlo sample stops the whole analysis.** The message names the invalid value, but not the sample. If no sample is within the target range, the results are also lost unless an `Output File` is set. | Run |
| N8 | **Arrays returned by `Quantity.unit[...]` are not copies.** Changing one in a plugin changes the stored quantity, while its base value stays the same. | Run |
| N9 | **Files are cached by name for the lifetime of the process** (`read_textfile`, `import_hourly_data`). A changed file is not read again, which matters for user interfaces and agents with long sessions. | Code |
| N10 | **Files are opened without an encoding**, so special characters depend on the system settings on Windows. | Code |

## 5. Comments on the planned items

Numbers refer to the list of changes from 2026-12-31. There are no comments on the items which are not listed.

| Item | Comment |
| --- | --- |
| 1. Plugin repository | **Introduce the base class first (R4).** All 23 plugins repeat the same constructor and pass their own name as text. Also needed before the move: (a) plugins import from each other, in one place on `master` and in three with #268 (`MACRS_depreciation`, `calculate_yearly_refills`, electrolyzer functions), so shared functions have to move to the core or the plugins have to depend on each other. (b) `Test_Plugin_A` to `Test_Plugin_E` belong in the tests. (c) Decide which end-to-end tests stay in the core, because nearly all of them need plugins. (d) `Contribution_Analysis` calls `LCA_Plugin` directly. |
| 2. Versions and releases | Remove `numba` before the first release. Pull requests which change results should be marked as such in the version or the changelog, because users need to know when a published number moves. |
| 3. Output files and logging | (a) The full `dcf.inp` of the PV+E case is 2.6 MB as JSON, but only 0.03 MB without its 24 long arrays. **Store long arrays separately**, so that agents can read the main file. (b) Write the file also when a run fails, with the error. (c) Give warnings a code and a location, not only a text, and add a strict mode in which they are errors. |
| 5. Ruff | No objection. The rule `S101` would find the remaining `assert` statements in `src`. |
| 7. Plugins used several times | **Do not follow #230 in passing `instance_suffix` to each plugin.** It changes the constructor of every plugin and replaces `@` in table names in two places. With a base class, the core can assign the tables of an instance. Duplicate rows in `Workflow` have to raise an error at the same time (S9). |
| 8. Input templates | Test the round trip: a generated and filled template has to run and give the reference value. Include the `Unit` column. |
| 9. Remove examples | Correct, since none of them runs. **Afterwards, no runnable example is left for users.** Add one current example that is run in CI. |
| 10. `Path` to `Multiplier` | **Decide R2 first.** Both change every input file, and users should only have to convert their files once. An old `Path` column has to raise an error. A warning is not enough, since the multiplier would be missing from the cost. |
| 13, 14. Documentation | Run the input files shown in the documentation in CI, so that they cannot become outdated again. |

## 6. Recommendations

Ranked by impact, then by effort. **Effort:** S is a change in one place, M in several modules, L in all plugins or input files. **Decision** marks changes to the input format, the plugin interface or the calculation, which need a maintainer's approval first.

| # | Recommendation | Fixes | Impact | Effort | Decision | Covered by a planned item |
| --- | --- | --- | --- | --- | --- | --- |
| R1 | Strict parser | S3, S4, S8, S9, S10, G6 | High | M | **Confirm** (some files that run today will be rejected) | No |
| R2 | Check units through paths, and remove the fixed EUR rate | S1, S5 | High | L | **Yes** | No, but has to precede item 10 |
| R3 | Current price indices | G7 | High | M | **Yes** | No |
| R4 | Plugin base class | Prepares items 1, 7, 11 | High | L | **Yes** | No, but has to precede item 1 |
| R5 | Public API and `validate` | No stable interface, no exception types | High | M | **Yes** | Partly (items 3, 8) |
| R6 | Compare units by dimension instead of text | Section 3.3, `eval()` | Medium | M | No | No |
| R7 | Clear rules for combining files and tables | S2, S7, G5 | High | S–M | **Yes** | No |
| R8 | CI for stacked pull requests and the oldest Python version | N4, G14 | Medium | S | No | No |
| R9 | LCA cache outside the export folder, based on content | G15 | Medium | S | No | No |
| R10 | Physical limits for inputs and outputs | N5, N6 | Medium | M | No | No |
| R11 | Corrections to the model | S6, N1, N2, N3 | Medium | S each | **Yes** (S6, N1, N3) | No |
| R12 | Robust analyses in long sessions | N7, N8, N9 | Medium | S each | No | No |

### R1. Strict parser

- Accept tables with leading and trailing pipes and with `:---`.
- Raise an error with file and line for duplicate tables and rows, rows with too many cells, text before the first table, and `nan` or `inf`.
- Accept commas only as thousands separators in groups of three. `5,500` stays valid, `0,0185` and `1.234,5` raise an error.
- One case cannot be detected: `1,234` stays 1234, even if 1.234 was meant.

This has the best ratio of benefit to effort. It should be a separate pull request before the input files are changed for item 10.

### R2. Units through paths (decision)

Today, `818 | {Photovoltaic > Nominal power > Value, kW} | USD` hides that 818 is in USD/kW. pyH2A cannot notice a wrong unit, because the row never states it.

| Option | Example | Effect |
| --- | --- | --- |
| **A. The unit column describes the value (recommended)** | `818 \| USD/kW \| {Photovoltaic > Nominal power > Value}` | pyH2A multiplies the units and compares the result with the dimension the plugin expects. S1 becomes impossible, and source values can be entered as published. Changes the input format. |
| B. Keep the format and check less | `818 \| {…, kW} \| USD` | Only the dimension of the path can be checked. `MW` instead of `kW` stays unnoticed. |

Option A needs R6 and a script that converts existing files. It fits into the same breaking change as item 10. For EUR, the rate should be stated in the input file, and EUR without a rate should raise an error.

### R3. Price indices (decision)

With #262, a reference year of 2024 raises an error. Studies in current prices are therefore not possible until the tables are extended.

- **Recommended:** update the public tables, and let an input file name its own index table for those which cannot be redistributed. The licence of the plant cost index (CEPCI) has to be checked.
- Alternative: extrapolate with the inflation rate, with a warning. This is simpler, but less accurate for plant costs.

### R4. Plugin base class (decision)

A class `Plugin` in the core contains the constructor, reads the inputs, calls `calculate()` and inserts the outputs. A plugin then only consists of its specification and its calculation.

- **Why now:** items 1, 7 and 11 each change all plugins. With a base class, the plugin name, the instance, the version and the generated docstring are handled in one place.
- **Compatibility:** plugins with the current constructor can keep working, so that open plugin pull requests are not blocked.

### R5. Public API and `validate` (decision)

Proposed functions, in one module:

| Function | Purpose |
| --- | --- |
| `load(input_file)` | Reads and merges the input. Does not run anything. |
| `validate(input)` | Checks tables, units, bounds, paths and the order of plugins, and returns **all** problems with their location instead of stopping at the first one. |
| `run(input, overrides)` | Works on a copy of the input and returns a result object. |
| `describe_plugins()` | Returns the specifications of all plugins. |

- Errors caused by the input get their own exception type, and names which were not found are answered with the closest match.
- The command line, the output files of item 3, the templates of item 8, the I/O browser of item 12 and any user interface should use these functions instead of internal ones.
- `validate` can also find inputs that no plugin produces and plugins in the wrong order, since the specifications are available without a run.

### R6. Units by dimension

Store a dimension as exponents of base dimensions instead of text. Then `kg/kWh` equals `kg/kW/h`, and `eval()` is no longer needed. Also add common units: `t`, `kPa`, `month`, `MMBtu`. Code that reads `Quantity.dimension` as text has to be adapted.

### R7. Combining files and tables (decision)

- **Scenario files (S2):** recommended is an error if a row replaces a value, but leaves out the path column that the base file uses for it. None of the 259 replaced rows in the test files does this, so valid files are hardly affected. The alternative is to drop the old multiplier silently, which is harder to notice.
- **Table groups (S7):** match the start of the table name instead of any part of it.
- **Tables for documentation (G5):** reserve names such as `Sources` and `Notes`, which are never reported as unused.
- **File paths:** resolve them relative to the input file instead of the working directory. Follow merged files over more than one level.

### R8 to R12

- **R8:** remove the branch filter for pull requests in `ci.yml`, and add the oldest supported Python version. Python 3.9 and 3.10 no longer receive updates, so raising the minimum to 3.11 is reasonable.
- **R9:** identify the LCA export by the content of its files, and allow a separate cache folder, for example for exports that are read-only.
- **R10:** limit yields and efficiencies to what is physically possible, add bounds to outputs, and accept integers wherever decimal numbers are accepted.
- **R11:** limit the hour angle to ±180°. This changes one reference value (photocatalytic with hourly irradiation, from 349.06 to 316.54 USD/kg with #262 and #268). Allow azimuths up to 360° with a documented direction. Decide whether partial start-up years are calculated proportionally or rejected, and which electricity price replaces the placeholder.
- **R12:** record invalid Monte Carlo samples instead of stopping, return read-only arrays from `Quantity`, and include the modification time in the file cache.

## 7. Suggested order

1. **Now, independent of other work:** R8 and R9, and R1 once it is confirmed.
2. **Before stage 2 changes the plugins and input files:** decide R2, R4 and R7.
3. **In stage 2:** R4 together with item 7, R6, then R2 and R7 together with item 10. R5 together with item 3.
4. **Before the first release with #262:** R3.
5. **Any time:** R10, R11, R12.

## 8. Method and limits

- **Tests:** the suite passes on `master` with Python 3.14 (346 passed, 1 skipped), and with #262 and #268 on Python 3.9, 3.11 and 3.14 (352 passed, 1 skipped), all on Linux. Windows and macOS were not tested.
- **Input problems:** modified copies of the PV+E base case were run with #262 and #268. About 40 of them were also run on `master`, where the unmodified file gives 4.1943 USD/kg. The findings are the same there, except for the index years.
- **Not reviewed:** the choice of economic and technical assumptions, the physical models apart from N1, and the numerical results of the LCA. #262 contains a separate audit of the cash flow.
