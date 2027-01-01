# Changelog files

Every pull request which changes the package (`src/pyH2A/`) adds at least one file to this folder. The files are the release notes, and their types determine the next version. Because every pull request adds its own file, pull requests do not conflict with each other.

Name the file `<topic>.<type>.md`, for example `npv-warning-limit.fixed.md`, and write one or more list items into it:

```markdown
- `Discounted_Cash_Flow_Plugin` no longer warns about a non-zero NPV because of rounding errors.
```

| Type | Use it for | Next version after 0.4 | Next version after 1.4 |
| --- | --- | --- | --- |
| `breaking` | Existing input files, plugins or scripts have to be changed | 0.5 | 2.0 |
| `added` | New features | 0.5 | 1.5 |
| `changed` | Changed behavior, including changed results | 0.5 | 1.5 |
| `fixed` | Bug fixes | 0.5 | 1.5 |
| `removed` | Removed features which nobody has to replace | 0.5 | 1.5 |
| `internal` | Changes without any effect for users, such as refactoring | no release | no release |

If several types apply, add one file for each. Pull requests which do not change the package (documentation, tests, CI) need no file and do not cause a release.

Do not edit or delete the files of earlier pull requests: a release contains the files which were added since the previous tag.

## How a release is made

After a merge into `master`, `.github/workflows/release.yml` runs the tests, calculates the version with `scripts/release.py`, uploads the package to PyPI, and creates the tag and the GitHub Release.

Automatic releases start after the first tag. To choose a version yourself, such as 0.1 for the first release or 1.0, start the *Release* workflow manually (*Actions > Release > Run workflow*) and enter the version.
