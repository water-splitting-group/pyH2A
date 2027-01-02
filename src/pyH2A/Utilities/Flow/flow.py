from __future__ import annotations

from dataclasses import dataclass, replace

import numpy as np

from pyH2A.Utilities.Physical_Properties.Physical_properties import Physical_properties
from pyH2A.Utilities.Unit_Handler import Quantity

SECONDS_PER_YEAR = 365 * 24 * 3600


@dataclass(frozen=True)
class Flow:
    '''Flow of energy between plugins, such as electricity or heat.

    Flows are never changed. Every method returns a new flow.

    Parameters
    ----------
    carrier : str
        What is flowing, such as 'electricity'.
    rate : Quantity
        Average rate in each period, with the shape (years, periods per
        year). Either axis has the length 1 if the flow is constant.
    source : str, optional
        Location at which the flow was created.
    share : float, optional
        Fraction of the source which this flow represents.
    '''

    carrier: str
    rate: Quantity
    source: str = ''
    share: float = 1.

    def with_rate(self, rate: np.ndarray) -> Flow:
        '''Return the same kind of flow with another rate in base units.'''

        return replace(self, rate = Quantity(rate, self.rate.base_unit), source = '', share = 1.)

    def take_share(self, fraction: float) -> Flow:
        '''Return a fraction of the flow, which still knows its source.'''

        taken = self.with_rate(self.rate.base_value * fraction)
        return replace(taken, source = self.source, share = self.share * fraction)

    def average_over(self, periods_per_year: int) -> Flow:
        '''Return the flow at a coarser resolution, such as 365 for days.'''

        rate = self.rate.base_value
        years, periods = rate.shape
        if periods == 1:
            return self

        averages = rate.reshape(years, periods_per_year, -1).mean(axis = 2)
        return self.with_rate(averages)

    def yearly_amount(self, number_of_years: int) -> np.ndarray:
        '''Return the amount per year in J or kg.'''

        yearly = self.rate.base_value.mean(axis = 1) * SECONDS_PER_YEAR
        return np.broadcast_to(yearly, (number_of_years,)).copy()

    def combine(self, other: Flow) -> Flow:
        '''Return the sum of two flows with the same carrier.'''

        if other.carrier != self.carrier:
            raise ValueError(f"Cannot combine '{self.carrier}' with '{other.carrier}'.")

        return self.with_rate(self.rate.base_value + other.rate.base_value)


@dataclass(frozen=True)
class Material_Flow(Flow):
    '''Flow of a substance or mixture in a single phase.

    Parameters
    ----------
    composition : dict
        Mass fraction of each species.
    temperature : Quantity, optional
        Temperature, a number or an array with the shape of the rate.
    pressure : Quantity, optional
        Pressure, a number or an array with the shape of the rate.
    phase : str, optional
        'S', 'L' or 'V', as in the properties package.
    '''

    composition: dict[str, float | np.ndarray] | None = None
    temperature: Quantity | None = None
    pressure: Quantity | None = None
    phase: str | None = None

    def species_rate(self, species: str) -> np.ndarray:
        '''Return the rate of one species in kg/s.'''

        return self.rate.base_value * self.composition[species]

    def specific_enthalpy(self) -> Quantity:
        '''Return the enthalpy per mass from the properties package.'''

        if self.temperature is None or self.phase is None:
            raise ValueError(f"Flow '{self.source}' has no temperature or phase.")

        fractions = {name: Quantity(value, '-') for name, value in self.composition.items()}
        enthalpy = Physical_properties.Enthalpy(
            self.temperature,
            self.pressure,
            fractions,
            self.phase,
        )
        return Quantity(enthalpy.unit['J'], 'J/kg')

    def combine(self, other: Flow) -> Flow:
        '''Return the sum of two material flows in the same state.'''

        has_conditions = self.temperature is not None or other.temperature is not None
        if has_conditions or self.phase != other.phase:
            raise NotImplementedError('Mixing at different conditions needs an energy balance.')

        total = self.rate.base_value + other.rate.base_value
        if self.composition == other.composition:
            return self.with_rate(total)

        divisor = np.where(total > 0, total, 1.)
        species_names = set(self.composition) | set(other.composition)
        composition = {}

        for name in species_names:
            own = self.rate.base_value * self.composition.get(name, 0.)
            added = other.rate.base_value * other.composition.get(name, 0.)
            composition[name] = (own + added) / divisor

        return replace(self.with_rate(total), composition = composition)
