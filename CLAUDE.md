# CLAUDE.md

pyH2A is a Python framework for techno-economic and life-cycle assessment. Markdown input files are parsed into a nested dictionary, plugins read from and write to that dictionary, and analysis modules evaluate the result.

**Simplicity and maintainability come first.** Prefer the smallest change that solves the problem, reuse existing utilities, and leave out options and abstractions nobody asked for.

Some older code predates these rules. New and modified code follows them. Do not copy an older pattern that conflicts with this file, and do not mix unrelated clean-up into a change.

## Commands

```bash
uv sync --extra performance          # install, including the sparse solver used in CI
uv run --extra performance pytest    # full suite, takes seconds
uv run --extra performance pytest src/tests/plugins/pec_plugin_test.py   # one file
uv run sphinx-build doc doc/_build   # build the documentation
uv run pyH2A run -i input.md -o output_directory
```

Always include `--extra performance` on Linux and Windows: with the SciPy fallback solver the suite takes minutes and the full PV+E LCA test misses its tolerance. Run tests from the repository root, because tests refer to input files by paths relative to it. The end-to-end LCA tests can rewrite tracked files in `Initial_Artifacts/`. Do not commit those changes unless the matrix export itself changed.

## Code layout

| Path | Contents |
| --- | --- |
| `src/pyH2A/run_pyH2A.py`, `cli_pyH2A.py` | Entry points |
| `src/pyH2A/Discounted_Cash_Flow.py` | Runs the workflow and holds the shared `inp` dictionary |
| `src/pyH2A/Plugins/` | One plugin per file |
| `src/pyH2A/Analysis/` | One analysis module per file |
| `src/pyH2A/Utilities/` | Shared functions, `constants.py`, input/output handling (`IO/`), units (`Unit_Handler/`) |
| `src/pyH2A/Config/` | Default input files and the openLCA unit mapping |
| `src/tests/` | Tests and their input files |
| `doc/` | Sphinx documentation (reStructuredText) |

## Code style

### Structure

- **Reduce nesting.** Break logic into small, self-contained functions instead of deep `if` / `with` / `try` ladders. Use early returns.
- **Avoid excessive fragmentation.** A helper must have one clear job that its name makes obvious.
- **No nested function definitions.** Keep functions at module level (or as methods) and pass extra data through parameters instead of closures.
- **Avoid `while` loops.** Prefer vectorized NumPy scans (boolean arrays, `np.convolve`, `np.searchsorted`, prefix sums) or bounded `for` loops.
- **One step per line.** Split complex one-line statements into simple individual lines with named intermediate results. Avoid inline `if` expressions (`a if condition else b`) in general, and use a regular `if` block instead.
- **Fail fast.** Avoid broad `try/except` and silent fallbacks, and let exceptions propagate. Raise a specific exception (`ValueError`, `KeyError`, `TypeError`) whose message names the location, such as `'top_key > middle_key > bottom_key'`, and the offending value.

For example, instead of

```python
return len(entries) > 1 and all(isinstance(num(entry), numbers.Number) or detect_path(entry) for entry in entries)
```

write

```python
if len(entries) < 2:
    return False

for entry in entries:
    is_number = isinstance(num(entry), numbers.Number)
    is_path = detect_path(entry)

    if not is_number and not is_path:
        return False

return True
```

### Naming

- **Use full words.** No single-letter or abbreviated variable names, even for mathematical quantities: `filtered_covariances`, not `P_f`; `lengthscale`, not `ell`. This includes loop variables.
- **Function names are verbs** describing the job: `resolve_functional_unit`, `load_matrices_from_folder`.
- Functions and variables use `snake_case`. A leading underscore marks a function used only within its module.
- Plugin and analysis classes use `Capitalized_Words_With_Underscores`, end in `_Plugin` or `_Analysis`, and have the same name as their file. They are imported by that name, so a mismatch breaks the workflow.
- Established interface names (`dcf`, `inp`, `print_info`) and import aliases (`np`, `plt`) stay as they are.

### Constants

Constants are uppercase and always live in `src/pyH2A/Utilities/constants.py`, with a comment where the name is not self-explanatory. Import them from there, and do not repeat literal keys or define constants in other modules. Units and conversion factors belong in the tables in `Utilities/Unit_Handler/config.py`.

### Docstrings

Every function has a NumPy-style docstring in `'''` quotes: a summary, then brief `Parameters` and `Returns` blocks, plus `Raises` or `Notes` where useful. Do not repeat type hints in prose.

**Docstrings of complex functions always contain an `Examples` section** showing example inputs and the resulting outputs. Simple functions do not need one.

```python
def parse_parameter(key, delimiter = '>'):
    '''Split a parameter path into its individual keys.

    Parameters
    ----------
    key : str
        Parameter path.
    delimiter : str, optional
        Character separating the keys.

    Returns
    -------
    parsed_keys : list of str
        Keys without surrounding whitespace.

    Examples
    --------
    >>> parse_parameter('PEC Cells > Lifetime > Value')
    ['PEC Cells', 'Lifetime', 'Value']
    '''
```

**Plugin class docstrings are parsed by the program.** `pyH2A generate` builds input templates from their `Parameters` and `Returns` sections. Write each entry as `Table > Row > Column : type`, with the description indented on the next line, and leave no blank lines within a section. Keep them in step with `input_dict` and `output_dict`.

### Comments and formatting

- Comments explain the why: hidden constraints, invariants, surprising decisions, references to bugs or tickets. Do not restate what well-named code already shows, and do not leave commented-out code behind.
- Separate logical blocks within a function with blank lines.
- The codebase contains both tab-indented and space-indented files. Match the file you are editing, never mix the two or re-indent a file as a side effect, and use four spaces in new files.
- Put spaces around `=` in keyword arguments and defaults (`print_info = False`), as most of the package does.
- Break long calls and formulas over several aligned lines, with one argument or factor per line.
- Use f-strings, and absolute imports (`from pyH2A.Utilities...`).

## Working with pyH2A data

- `dcf.inp` is how plugins exchange information. It is addressed as `inp[top_key][middle_key][bottom_key]`, meaning table, row and column of the input file.
- Physical values are `Quantity` objects. Create them with a unit, `Quantity(5, 'kg/day')`, and read them in the unit the calculation needs, `value.unit['kg/s']`. Never convert units by hand.
- `Quantity` has no `__eq__` or `__hash__`. Compare values in an explicit unit, and pass plain numbers to `@lru_cache` functions.
- The functional unit is configurable. Use `dcf.functional_unit` instead of assuming kg of hydrogen in general-purpose code.

### Plugins

`Plugins/PEC_Plugin.py` is a good reference. A plugin has this shape:

- `__init__(self, dcf, print_info, run = True)` calls `_set_up(dcf)` and, if `run` is true, `_run(dcf)`.
- `_set_up` defines `input_dict` and `output_dict`: type, bounds, dimension, `optional` and `description` for every value. Bounds are in base units.
- `_run` calls `input_resolver_function`, then the calculation methods, then `output_inserter_function`. Validation belongs in the dictionaries, not in the calculations.
- Calculation methods store results as attributes, which `output_dict` refers to by name through `inserted_value`.

The execution order comes from `Position` in the `Workflow` table. The defaults use multiples of 100, so new plugins fit in between.

A new plugin also needs a unit test, an end-to-end test, a page in `doc/plugins/` and an entry in `doc/plugins/plugins.rst`.

## Tests

New code is accompanied by tests. **Focus on integration and end-to-end tests, not just unit tests.** A bug fix includes a test that fails without the fix.

**Keep tests as simple as possible**, ideally end-to-end: define the ground truth, run pyH2A on an input file, and compare the two. As far as possible, use `check_dicts(actual, expected)` for the comparison instead of a series of individual assertions. It compares nested dictionaries, including `Quantity` objects, arrays and strings.

```python
from pyH2A.run_pyH2A import pyH2A
from pyH2A.Utilities.Unit_Handler import Quantity
from tests.Utilities.check_dicts_for_testing import check_dicts


def test_pec_base():
    '''End-to-end test of the PEC base case.'''

    ground_truth = {
        'Value': Quantity(139.41887561917213, 'USD/kg[H2]'),
        'Processed': 'Yes',
    }

    result = pyH2A(
        'src/tests/end_to_end/PEC_Base_test.md',
        'src/tests/end_to_end/'
    )

    check_dicts(result.base_case.inp['Dependent Variables']['Levelized cost'], ground_truth)
```

- `src/tests/e2e_lcoh/` and `src/tests/e2e_lca/` run complete input files and compare the final result with a reference value. Input files for `e2e_lcoh` are in `src/tests/end_to_end/`; variants in `upper_level_files/` merge a base file and override only what they test.
- `src/tests/plugins/` tests single plugins with a minimal `DummyDCF`, and `src/tests/Utilities/` tests shared functions.
- Test files are named `<subject>_test.py`. Use `pytest.mark.parametrize` with `ids` for several cases. Where `check_dicts` does not fit, use `pytest.approx` with an explicit tolerance.
- Reference values protect the economic and environmental model. If one changes, find out why. Update it only when the change is intended, and explain it in the pull request. Never loosen a tolerance to make a test pass.

## Documentation, changelog and versions

- **Update documentation in the same change as the code**: docstrings, the pages in `doc/`, and `README.md` where affected.
- **Record every user-visible change in `CHANGELOG.md`** at the repository root, under `Unreleased`, grouped into Added, Changed, Fixed and Removed. Mark breaking changes. If the file does not exist yet, create it with your change.
- **Keep versions consistent.** The version is set in both `pyproject.toml` and `src/pyH2A/__init__.py`; run `uv lock` after changing it. Versions follow PEP 440 (currently alpha releases, `0.0aN`). Change the version when preparing a release, and move the `Unreleased` entries under the new version with its date.

## Pull requests

- Branch from `master` and keep each pull request to one topic. Titles are concise and imperative.
- Fill in `.github/pull_request_template.md`. State what changed, why, and how it was tested.

## Keeping this file current

When a maintainer gives feedback, on a pull request or elsewhere, decide whether it applies only to that change or to the codebase in general. **If it is general, add it to this file or modify the existing rule, in the same pull request**, and say so in your reply.

- Write the general rule, not the individual case.
- Change or replace a rule that the feedback contradicts, so that the file never holds two conflicting rules.
- Keep this file short. Merge related rules and remove outdated ones.
