# Changelog

All user-visible changes to pyH2A are recorded in this file.

## Unreleased

### Added

- `Capital_Cost_Plugin` returns `Depreciable Capital Costs > Annual debt`, the debt-financed capital
  spent in each year, which `Discounted_Cash_Flow_Plugin` now requires.

### Changed

- **Breaking:** the fractions in the `Construction` table must sum to 100%. Other sums raise a
  `ValueError` instead of giving a wrong levelized cost.

### Fixed

- Other variable operating costs are now corrected for the inflation between reference year and
  start-up year, like all other costs. This raises the levelized cost of models with other variable
  operating costs.
- Planned replacements with an interval equal to or longer than the plant life are no longer charged
  in the last year of operation.
- With several construction years, debt is now drawn as capital is spent, at the prices of that
  year, and interest is only paid on the debt drawn so far. Before, the whole debt was drawn at the
  prices of the first year.
- Property tax in the PEC and photocatalytic input files is no longer inflated twice. Own input files
  should refer to `Total Capital Costs > Total > Value` instead of `Total Capital Costs > Inflated >
  Value` in `Other Fixed Operating Costs`, because `Other_Fixed_Operating_Cost_Plugin` applies the
  inflator.
