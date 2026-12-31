# CLAUDE.md

pyH2A is a Python framework for techno-economic and life-cycle assessment. Markdown input files are parsed into a nested dictionary, plugins read from and write to that dictionary, and analysis modules evaluate the result.

**Simplicity and maintainability come first.** Prefer the smallest change that solves the problem, reuse existing utilities, and leave out options and abstractions nobody asked for.

**Consult the user before making major design decisions.** Examples are changes to the input file format, the plugin interface or other public interfaces, new dependencies, new modules or abstractions that other code will build on, and changes to the calculation method. Present the options briefly with a recommendation, and wait for the answer before implementing one. Decide minor details yourself and mention them in the pull request.

Some older code predates these rules. New and modified code follows them. Do not copy an older pattern that conflicts with this file, and do not mix unrelated clean-up into a change.

## Commands

```bash
uv sync --extra performance          # install, including the sparse solver used in CI
uv run --extra performance pytest    # full suite, takes seconds
uv run --extra performance pytest tests/plugins/pec_plugin_test.py   # one file
uv run ruff check path/to/file.py    # lint the files you changed
uv run sphinx-build doc doc/_build   # build the documentation
uv run pyH2A run -i input.md -o output_directory
```

Always include `--extra performance` on Linux and Windows: with the SciPy fallback solver the suite takes minutes and the full PV+E LCA test misses its tolerance. Run tests from the repository root, because tests refer to input files by paths relative to it. Ruff only lints: `ruff format` is switched off, because it cannot keep the spaces around `=` in keyword arguments. The end-to-end LCA tests can rewrite tracked files in `Initial_Artifacts/`. Do not commit those changes unless the matrix export itself changed.

## Code layout

| Path | Contents |
| --- | --- |
| `src/pyH2A/run_pyH2A.py`, `cli_pyH2A.py` | Entry points |
| `src/pyH2A/Discounted_Cash_Flow.py` | Runs the workflow and holds the shared `inp` dictionary |
| `src/pyH2A/Plugins/` | One plugin per file |
| `src/pyH2A/Analysis/` | One analysis module per file |
| `src/pyH2A/Utilities/` | Shared functions, input/output handling (`IO/`), units (`Unit_Handler/`) |
| `src/pyH2A/Config/` | Default input files, `constants.py` and the openLCA unit mapping |
| `tests/` | Tests and their input files |
| `doc/` | Sphinx documentation (reStructuredText) |
| `changelog.d/` | One changelog file per change |
| `scripts/` | Scripts for development and releases |
| `Graphics/` | Logo and artwork, not part of the installed package |

## Code style

### Structure

- **Reduce nesting.** Break logic into small, self-contained functions instead of deep `if` / `with` / `try` ladders. Use early returns.
- **Avoid excessive fragmentation.** A helper must have one clear job that its name makes obvious.
- **No nested function definitions.** Keep functions at module level (or as methods) and pass extra data through parameters instead of closures.
- **Avoid `while` loops.** Prefer vectorized NumPy scans (boolean arrays, `np.convolve`, `np.searchsorted`, prefix sums) or bounded `for` loops.
- **One step per line.** Split complex one-line statements into simple individual lines with named intermediate results. Avoid inline `if` expressions (`a if condition else b`) in general, and use a regular `if` block instead.
- **Group similar lines.** Keep lines that do the same kind of work together in one block, such as reading inputs, calculating, and storing results, instead of alternating between them.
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
    number = num(entry)
    is_number = isinstance(number, numbers.Number)
    is_path = detect_path(entry)

    if not is_number and not is_path:
        return False

return True
```

- **Log instead of printing.** Use `logger = logging.getLogger(__name__)` at module level. Warnings about an input give its location with `extra = {'location': 'Table > Row > Column'}`. Insert varying values as arguments (`logger.warning('NPV: %s', npv)`), because repeated warnings are recognized by their template.

### Naming

- **Use full words.** No single-letter or abbreviated variable names, even for mathematical quantities: `filtered_covariances`, not `P_f`; `lengthscale`, not `ell`. This includes loop variables.
- **Function names are verbs** describing the job: `resolve_functional_unit`, `load_matrices_from_folder`.
- Functions and variables use `snake_case`. A leading underscore marks a function used only within its module.
- Plugin and analysis classes use `Capitalized_Words_With_Underscores`, end in `_Plugin` or `_Analysis`, and have the same name as their file. They are imported by that name, so a mismatch breaks the workflow.
- Established interface names (`dcf`, `inp`, `print_info`) and import aliases (`np`, `plt`) stay as they are.

### Constants

Constants are uppercase, with a comment where the name is not self-explanatory. Constants which are only used by one plugin are defined at the top of this plugin, after the imports. All others live in `src/pyH2A/Config/constants.py`: import them from there, and do not repeat literal keys or define constants in other modules. Units and conversion factors belong in the tables in `Utilities/Unit_Handler/config.py`.

### Type hints

**Function and class definitions always use type hints**, for every parameter and for the return value. This includes methods and the fields of dataclasses. `__init__`, tests and other functions without a return value are marked `-> None`. `self` needs no hint, and neither does `dcf` in plugins, so that they do not import the core class.

- Be specific: `list[str]` rather than `list`, `Quantity` rather than `object`. Physical values are `Quantity`, arrays are `np.ndarray`.
- Write alternatives as `float | np.ndarray` and optional values as `str | None`. Start the module with `from __future__ import annotations`, because pyH2A supports Python 3.9, where this syntax otherwise fails.
- If importing a class only for a hint causes a circular import, import it under `if TYPE_CHECKING:`.

### Docstrings

Every function has a NumPy-style docstring in `'''` quotes: a summary, then brief `Parameters` and `Returns` blocks, plus `Raises` or `Notes` where useful. Do not repeat type hints in prose.

**Docstrings of complex functions always contain an `Examples` section** showing example inputs and the resulting outputs. Simple functions do not need one.

```python
def parse_parameter(key: str,
                    delimiter: str = '>') -> list[str]:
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

### Arguments

**Spread arguments across lines, one argument per line**, in function definitions with more than one argument and in long function calls. Short calls with a few simple arguments stay on one line, such as `isinstance(value, str)` or `Quantity(5, 'kg/day')`.

Either align the arguments with the opening bracket, or use a hanging indent with a trailing comma and the closing bracket on its own line. In definitions, align with the opening bracket.

```python
def resolve_plant_capacity(top_key: str,
                           middle_key: str,
                           row_specification: dict,
                           dcf: Discounted_Cash_Flow) -> Quantity:
    capacity = value_resolver_function(
        top_key,
        middle_key,
        'Value',
        row_specification,
        dcf,
        return_specification = False,
    )

    return Quantity(capacity, 'kg/day')
```

### Comments

- Comments explain the why: hidden constraints, invariants, surprising decisions, references to bugs or tickets. Do not restate what well-named code already shows, and do not leave commented-out code behind.
- Write comments as complete sentences, starting with `# `, and update them with the code. A comment that contradicts the code is worse than none. Use inline comments sparingly, separated from the code by two spaces.

### PEP 8

**All Python code follows common best practices, especially [PEP 8](https://peps.python.org/pep-0008/).** Where this file is more specific, this file wins. The most important points are:

- **Indentation:** use four spaces per level. Some older files use tabs: match the file you are editing, never mix the two, and do not re-indent a file as a side effect.
- **Line length:** at most 99 characters for code, and 72 for comments and docstrings. Wrap inside brackets instead of using backslashes.
- **Formulas:** break long formulas before the operator, with one term or factor per line.
- **Blank lines:** two around top-level functions and classes, one around methods, and single blank lines between logical blocks within a function.
- **Imports:** at the top of the file, one module per line, in three groups separated by blank lines (standard library, third-party, pyH2A). Use absolute imports, and no wildcard imports.
- **Whitespace:** one space around assignments and comparisons and after commas; none directly inside brackets, before commas or colons, or at the end of a line. Do not pad with spaces to align `=` signs.
- **Statements:** one per line, with the body of `if` and `for` on its own line. Use `def` instead of assigning a `lambda` to a name.
- **Comparisons:** use `is None` and `is not None`, `isinstance()` instead of comparing types, `if values:` instead of `if len(values):` for lists, strings and dictionaries, and `if flag:` instead of `if flag is True:`. The truth value of a NumPy array is ambiguous, so check `array.size`.
- **Strings:** use `startswith()` and `endswith()` instead of slicing. Use f-strings for formatting.
- **Exceptions:** catch specific exceptions, never use a bare `except:`, and keep the `try` block to the one operation that can fail. Chain with `raise ... from error` when replacing an exception.
- **Returns:** either every `return` in a function returns a value or none does. Write `return None` explicitly where needed.
- **Resources:** open files with a `with` statement.

pyH2A deliberately differs from PEP 8 in these points. Do not "correct" them:

- Spaces around `=` in keyword arguments and defaults (`print_info = False`).
- `Capitalized_Words_With_Underscores` for plugin and analysis classes and their files.
- `'''` instead of `"""` for docstrings.

## Working with pyH2A data

- `dcf.inp` is how plugins exchange information. It is addressed as `inp[top_key][middle_key][bottom_key]`, meaning table, row and column of the input file.
- Physical values are `Quantity` objects. Create them with a unit, `Quantity(5, 'kg/day')`, and read them in the unit the calculation needs, `value.unit['kg/s']`. Never convert units by hand.
- `Quantity` has no `__eq__` or `__hash__`. Compare values in an explicit unit, and pass plain numbers to `@lru_cache` functions.
- **The notation of a path in an input file depends on who reads it:**
  - **Workflow (plugins): curly braces with a unit**, `{Table > Row > Column, unit}`. The input resolver replaces the path with the value at this location, converted to the unit.
  - **Analysis modules (meta workflow): plain text**, `Table > Row > Column`, with the unit in a separate column where one is needed (`Path to variable` and `Variable unit`). The input resolver passes the path on as text, and the module looks up the location itself, because results do not exist before the model has run.
- **`input_resolver_function` is always called first**, in plugins and in analysis modules, before any calculation or model run. Only use the resolved input afterwards.
- The functional unit is configurable. Use `dcf.functional_unit` instead of assuming kg of hydrogen in general-purpose code.

### Plugins

`Plugins/PEC_Plugin.py` is a good reference. A plugin has this shape:

- `__init__(self, dcf, print_info, run = True)` calls `_set_up(dcf)` and, if `run` is true, `_run(dcf)`.
- `_set_up` defines `input_dict` and `output_dict`: type, bounds, dimension, `optional` and `description` for every value. Bounds are in base units.
- `_run` calls `input_resolver_function`, then the calculation methods, then `output_inserter_function`. Validation belongs in the dictionaries, not in the calculations.
- Calculation methods store results as attributes, which `output_dict` refers to by name through `inserted_value`.

**Plugins are not coupled into the core.** Code outside `Plugins/` works with any plugin: it does not contain names of plugins, or tables, rows and special cases which belong to individual plugins (for example, a list of the cost tables of some plugins in `constants.py`). A plugin therefore has to insert complete and final results, such as contributions which are totals over the plant lifetime. Analysis modules only read them. The only exception is `Contribution_Analysis`, which calls methods of `LCA_Plugin` to calculate the breakdown of life cycle impacts.

The execution order comes from `Position` in the `Workflow` table. The defaults use multiples of 100, so new plugins fit in between.

A new plugin also needs a unit test, an end-to-end test, a page in `doc/plugins/` and an entry in `doc/plugins/plugins.rst`.

## Tests

New code is accompanied by tests. **Focus on integration and end-to-end tests, not just unit tests.** A bug fix includes a test that fails without the fix.

**Keep tests as simple as possible**, ideally end-to-end: define the ground truth, run pyH2A on an input file, and compare the two. As far as possible, use `check_dicts(actual, expected)` for the comparison instead of a series of individual assertions. It compares nested dictionaries, including `Quantity` objects, arrays and strings.

**Group similar lines in tests**: first all ground truths, then the pyH2A run, then the values read from the result, and all `check_dicts` calls in one block at the end of the test function.

```python
from pyH2A.run_pyH2A import pyH2A
from pyH2A.Utilities.Unit_Handler import Quantity
from tests.Utilities.check_dicts_for_testing import check_dicts


def test_pec_base() -> None:
    '''End-to-end test of the PEC base case.'''

    ground_truth = {
        'Value': Quantity(139.41887561917213, 'USD/kg[H2]'),
        'Processed': {'Value'},
    }

    result = pyH2A(
        'tests/end_to_end/PEC_Base_test.md',
        'tests/end_to_end/',
    )
    dependent_variables = result.base_case.inp['Dependent Variables']

    check_dicts(dependent_variables['Levelized cost'], ground_truth)


if __name__ == '__main__':
    test_pec_base()
```

**End-to-end test files always end with an `if __name__ == '__main__':` section** that runs the test manually from within the file, as shown above. For a parametrized test, call it there with one of its cases. Run it as a module from the repository root, so that the `tests` package is found, for example `uv run --extra performance python -m tests.e2e_lcoh.plugin_IO_test`.

- `tests/e2e_lcoh/` and `tests/e2e_lca/` run complete input files and compare the final result with a reference value. Input files for `e2e_lcoh` are in `tests/end_to_end/`; variants in `upper_level_files/` merge a base file and override only what they test.
- `tests/plugins/` tests single plugins with a minimal `DummyDCF`, and `tests/Utilities/` tests shared functions.
- Test files are named `<subject>_test.py`. Use `pytest.mark.parametrize` with `ids` for several cases. Where `check_dicts` does not fit, use `pytest.approx` with an explicit tolerance.
- Reference values protect the economic and environmental model. If one changes, find out why. Update it only when the change is intended, and explain it in the pull request. Never loosen a tolerance to make a test pass.

## Documentation, changelog and versions

- **Update documentation in the same change as the code**: docstrings, the pages in `doc/`, and `README.md` where affected.
- **Every pull request that changes `src/pyH2A/` adds a file `changelog.d/<topic>.<type>.md`**, with one of the types `breaking`, `added`, `changed`, `fixed`, `removed` or `internal`. The files are the release notes. `changelog.d/README.md` describes the types.
- **Never set a version by hand.** It comes from the git tag, which is created automatically when a pull request is merged. The type of the changelog file determines the next version: use `breaking` whenever existing input files, plugins or scripts have to be changed. Versions have two numbers, such as `0.4`.

## Pull requests

- Branch from `master` and keep each pull request to one topic. Titles are concise and imperative.
- **Give every branch a human-readable name that says what is being worked on**, with a prefix for the type of change: `feat/`, `fix/`, `refactor/`, `doc/`, `test/` or `chore/`. For example, `fix/npv-warning-limit`, not `claude/project-thread-zc76cl` or `fix/issue_108`. This also applies to branches created by AI agents.
- Fill in `.github/pull_request_template.md`. State what changed, why, and how it was tested.

## Keeping this file current

When a maintainer gives feedback, on a pull request or elsewhere, decide whether it applies only to that change or to the codebase in general. **If it is general, add it to this file or modify the existing rule, in the same pull request**, and say so in your reply.

- Write the general rule, not the individual case.
- Change or replace a rule that the feedback contradicts, so that the file never holds two conflicting rules.
- Keep this file short. Merge related rules and remove outdated ones.
