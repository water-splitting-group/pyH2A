from pyH2A.Utilities.IO import input_resolver_function, output_inserter_function
from pyH2A.Utilities.Unit_Handler.quantity import Quantity
from pyH2A.Utilities.Physical_Properties.Physical_properties import Physical_properties as PP
from pyH2A.Utilities.newton_solver import bounded_newton
from numba import njit
import numpy as np

class Membrane_Separator_Recovery_Specified_Plugin:
    '''Simulation of a gas separation membrane, 0D at steady state, hour by hour. Both sides of the membrane are perfectly mixed.
    The membrane area adapts every hour so that the imposed recovery of the key species is met. The permeate becomes the Main Stream.
    '''
    def __init__(self, dcf, print_info, run = True):
        self._set_up(dcf)
        if run:
            self._run(dcf)

    def _set_up(self, dcf):

        self.functional_unit = dcf.functional_unit

        self.input_dict = {
            "Time": {
                "Years": {
                    "Value": {
                        "type": {dict,},
                        "bounds": (None, None),
                    },
                    "Unit": {
                        "dimension": "dimensionless",
                    },
                    "optional": False,
                    "description": "Dictionary containing all time-related quantities."
                },
            },
            "Membrane Separator": {
                "Key recovered species": {
                    "Value": {
                        "type": {str,},
                    },
                    "Unit": {
                        "dimension": "dimensionless",
                    },
                    "optional": False,
                    "description": "Species whose recovery is imposed."
                },
                "Key species recovery": {
                    "Value": {
                        "type": {int,float,},
                        "bounds": (0, 1),
                    },
                    "Unit": {
                        "dimension": "dimensionless",
                    },
                    "optional": False,
                    "description": "Ratio of the key species flowrate in the permeate to its flowrate in the feed."
                },
                "Permeate pressure": {
                    "Value": {
                        "type": {int,float,},
                        "bounds": (0, None),
                    },
                    "Unit": {
                        "dimension": "pressure",
                    },
                    "optional": False,
                    "description": "Pressure on the low-pressure side of the membrane."
                },
            },
            "Membrane Permeances": {
                "<...>": {
                    "Value": {
                        "type": {int,float,},
                        "bounds": (0, None),
                    },
                    "Unit": {
                        "dimension": "substance/time/pressure/area",
                    },
                    "optional": False,
                    "description": "Permeance of each species of the Main Stream (one row per species)."
                },
            },
            "Main Stream": {
                "Is independent from year":  {
                    "Value": {
                        "type": {int,float,},
                        "bounds": (0, None),
                    },
                    "Unit": {
                        "dimension": "dimensionless",
                    },
                    "optional": True,
                    "description": "if True: all the years behave identically. Else: each year has to be solved."
                },
                "Temperature": {
                    "Value": {
                        "type": {dict,},
                        "bounds": (0, None),
                    },
                    "Unit": {
                        "dimension": "absolute_temperature",
                    },
                    "optional": False,
                    "description": "Mixture inlet temperature, dictionary of years whose items are hourly arrays. The separation is isothermal."
                },
                "Pressure": {
                    "Value": {
                        "type": {int,float,},
                        "bounds": (0, None),
                    },
                    "Unit": {
                        "dimension": "pressure",
                    },
                    "optional": False,
                    "description": "Mixture inlet pressure, i.e. retentate pressure."
                },
                "Mass fraction": {
                    "Value": {
                        "type": {dict,},
                        "bounds": (0, None),
                    },
                    "Unit": {
                        "dimension": "dimensionless",
                    },
                    "optional": False,
                    "description": "Mixture inlet mass fraction of each component, dictionary of years whose items are hourly arrays."
                },
                "Mass flow (hourly)": {
                    "Value": {
                        "type": {dict,},
                        "bounds": (0, None),
                    },
                    "Unit": {
                        "dimension": "mass",
                    },
                    "optional": False,
                    "description": "Mixture inlet mass flow, dictionary of years whose items are hourly arrays."
                },
            },
        }

        self.output_dict = {
            "Membrane Separator": {
                "Hourly key species purity": {
                    "Value": {
                        "inserted_value": "hourly_key_purity",
                        "type": {dict,},
                        "dimension": "dimensionless",
                    },
                    "optional": False,
                    "description": "Molar fraction of the key species in the permeate, dictionary of years whose items are hourly arrays."
                },
                "Hourly separation factor": {
                    "Value": {
                        "inserted_value": "hourly_separation_factor",
                        "type": {dict,},
                        "dimension": "dimensionless",
                    },
                    "optional": False,
                    "description": "Separation factor of the key species k with respect to each other species i, (x_k^P/x_i^P)/(x_k^R/x_i^R), dictionary of years whose items are dictionaries of hourly arrays."
                },
                "Membrane area": {
                    "Value": {
                        "inserted_value": "membrane_area",
                        "type": {float,},
                        "dimension": "area",
                    },
                    "optional": False,
                    "description": "Maximum of the hourly membrane areas, used for sizing."
                },
            },
            "Main Stream": {
                "Pressure": {
                    "Value": {
                        "inserted_value": "outlet_pressure",
                        "type": {int,float,},
                        "dimension": "pressure",
                    },
                    "optional": False,
                    "description": "Mixture outlet pressure, i.e. permeate pressure."
                },
                "Specific enthalpy": {
                    "Value": {
                        "inserted_value": "outlet_enthalpy",
                        "type": {dict,},
                        "dimension": "energy/mass",
                    },
                    "optional": False,
                    "description": "Mixture outlet specific enthalpy, at the inlet temperature (isothermal separation), dictionary of years whose items are hourly arrays."
                },
                "Mass fraction": {
                    "Value": {
                        "inserted_value": "outlet_mass_fraction",
                        "type": {dict,},
                        "dimension": "dimensionless",
                    },
                    "optional": False,
                    "description": "Mixture outlet mass fraction, dictionary of years whose items are hourly arrays."
                },
                "Mass flow (hourly)": {
                    "Value": {
                        "inserted_value": "hourly_mass_flow",
                        "type": {dict,},
                        "dimension": "mass",
                    },
                    "optional": False,
                    "description": "Mixture outlet mass flow, dictionary of years whose items are hourly arrays."
                },
            },
        }

    def _run(self, dcf):
        self.input_dict_resolved = input_resolver_function(self.input_dict, dcf, 'Membrane_Separator_Recovery_Specified_Plugin')

        self.separation()

        output_inserter_function(self.output_dict, self, dcf, 'Membrane_Separator_Recovery_Specified_Plugin')

    def separation(self):
        '''Hourly calculation of permeate fluid proeprties and flowrate.
        The primary (unknown) variable that is assumed to be adjusted is the membrane area. More specifically, the separator has a total membrane area sized to cover the most demanding scenario, 
        but it is assumed that this area is split into numerous modules that can be turned ON or OFF as needed ; we just treate the problem as continuous as an approximation.
        The syste is reworked so only one implicit equation must be reolved, involving the stage cut theta = F^P / F^in:
        sum_i x_i^Permeate(theta) = 1. 
        The other variables are then explicit:
        x_i^Permeate = alpha_i z_i / (b_i theta + c_i), with b_i = (1 - R) / R + r + alpha_i (1 - r) and c_i = r (alpha_i - 1)
        x_i^Retentate = (z_i - theta x_i^Permeate) / (1 - theta)
        A = R z_k F^in / J_k, with J_k = Pi_k (P^Retentate x_k^Retentate - P^Permeate x_k^Permeate)
        where z_i is the inlet molar fraction, x_i^Permeate and x_i^Retentate the permeate and retentate molar fractions, alpha_i = Pi_i / Pi_k the permeance relative to the key species k,
        r = P^Permeate / P^Retentate the pressure ratio, R the key species recovery, F^in the inlet molar flow and A the membrane area.
        '''

        self.outlet_pressure = self.input_dict_resolved['Membrane Separator']['Permeate pressure']['Value']

        key_species = self.input_dict_resolved['Membrane Separator']['Key recovered species']['Value']
        # Dimensionless quantities introduced to rewrite the implicit system as a function of a unique variable
        recovery = self.input_dict_resolved['Membrane Separator']['Key species recovery']['Value'].unit['-']
        pressure_ratio = self.input_dict_resolved['Membrane Separator']['Permeate pressure']['Value'].unit['Pa'] / self.input_dict_resolved['Main Stream']['Pressure']['Value'].unit['Pa']
        # stage cut in the limit of an infinite membrane area (no driving force left for the key species)
        minimum_stage_cut = pressure_ratio * recovery / (1 - recovery + pressure_ratio * recovery)

        relative_permeance = {species: self.input_dict_resolved['Membrane Permeances'][species]['Value'].unit['mol/s/Pa/m2']
                                /
                                self.input_dict_resolved['Membrane Permeances'][key_species]['Value'].unit['mol/s/Pa/m2']
                                for species in self.input_dict_resolved['Main Stream']['Mass fraction']['Value'][0]}
        auxiliary_stage_cut_slope = {species: (1 - recovery) / recovery + pressure_ratio + relative_permeance[species] * (1 - pressure_ratio) for species in self.input_dict_resolved['Main Stream']['Mass fraction']['Value'][0]}
        auxiliary_stage_cut_offset = {species: pressure_ratio * (relative_permeance[species] - 1) for species in self.input_dict_resolved['Main Stream']['Mass fraction']['Value'][0]}

        # The hourly solver works on arrays (numba). Non-permeating species are left out: their permeate molar fraction is 0, but would lead to 0/0 at the minimum stage cut.
        permeating_species = [species for species in self.input_dict_resolved['Main Stream']['Mass fraction']['Value'][0] if relative_permeance[species] > 0]

        self.hourly_key_purity = {}
        self.hourly_separation_factor = {}
        self.outlet_mass_fraction = {}
        self.outlet_enthalpy = {}
        self.hourly_mass_flow = {}
        membrane_sizing_area_m2 = 0

        if ('Is independent from year' in self.input_dict_resolved['Main Stream']) and (bool(self.input_dict_resolved['Main Stream']['Is independent from year']['Value'].unit['-']) is True):
            years = np.array([0])
        else:
            years = self.input_dict_resolved['Time']['Years']['Value']['Operation years relative'].unit['-']

        for year in years:
            year = round(year)

            # mass fractions are converted on a 1 kg basis: inlet_mol_per_kg is the amount of each species per kg of mixture
            inlet_mol_per_kg, inlet_mol_fraction = PP.Mass_to_substance(self.input_dict_resolved['Main Stream']['Mass fraction']['Value'][year])

            inlet_molar_flow = Quantity(self.input_dict_resolved['Main Stream']['Mass flow (hourly)']['Value'][year].unit['kg']
                                        *
                                        sum(mol.unit['mol'] for mol in inlet_mol_per_kg.values()),
                                        'mol')


            stage_cut = solve_stage_cut(np.column_stack([inlet_mol_fraction[species].unit['-'] for species in permeating_species]),
                                        np.array([relative_permeance[species] for species in permeating_species]),
                                        np.array([auxiliary_stage_cut_slope[species] for species in permeating_species]),
                                        np.array([auxiliary_stage_cut_offset[species] for species in permeating_species]),
                                        minimum_stage_cut)

            permeate_mol_fraction = {species: Quantity(relative_permeance[species] * inlet_mol_fraction[species].unit['-'] / (auxiliary_stage_cut_slope[species] * stage_cut + auxiliary_stage_cut_offset[species]),
                                                       '-')
                                     for species in inlet_mol_fraction}
            retentate_mol_fraction = {species: Quantity((inlet_mol_fraction[species].unit['-'] - stage_cut * permeate_mol_fraction[species].unit['-']) / (1 - stage_cut),
                                                        '-')
                                      for species in inlet_mol_fraction}


            key_species_flux_mol_s_m2 = (self.input_dict_resolved['Membrane Permeances'][key_species]['Value'].unit['mol/s/Pa/m2']
                                         *
                                         (self.input_dict_resolved['Main Stream']['Pressure']['Value'].unit['Pa'] * retentate_mol_fraction[key_species].unit['-']
                                          -
                                          self.input_dict_resolved['Membrane Separator']['Permeate pressure']['Value'].unit['Pa'] * permeate_mol_fraction[key_species].unit['-']))

            hourly_membrane_area_m2 = (recovery
                                       *
                                       inlet_mol_fraction[key_species].unit['-']
                                       *
                                       Quantity(inlet_molar_flow.unit['mol'], 'mol/h').unit['mol/s']
                                       /
                                       key_species_flux_mol_s_m2)
            membrane_sizing_area_m2 = max(np.max(hourly_membrane_area_m2), membrane_sizing_area_m2)

            self.hourly_key_purity[year] = permeate_mol_fraction[key_species]
            self.hourly_separation_factor[year] = {species: Quantity(permeate_mol_fraction[key_species].unit['-'] * retentate_mol_fraction[species].unit['-']
                                                                     /
                                                                     (permeate_mol_fraction[species].unit['-'] * retentate_mol_fraction[key_species].unit['-']),
                                                                     '-')
                                                   for species in inlet_mol_fraction if species != key_species}

            # permeate molar fractions are converted on a 1 mol basis: outlet_kg_per_mol is the mass of each species per mol of permeate
            outlet_kg_per_mol, self.outlet_mass_fraction[year] = PP.Substance_to_mass(permeate_mol_fraction)
            self.hourly_mass_flow[year] = Quantity(stage_cut
                                                   *
                                                   inlet_molar_flow.unit['mol']
                                                   *
                                                   sum(mass.unit['kg'] for mass in outlet_kg_per_mol.values()),
                                                   'kg')

            h_out = PP.Enthalpy(T=self.input_dict_resolved['Main Stream']['Temperature']['Value'][year],
                                P=self.outlet_pressure,
                                amount=self.outlet_mass_fraction[year],
                                phase='V',
                                composition_basis='mass')
            self.outlet_enthalpy[year] = Quantity(h_out.unit['J'], 'J/kg')

            # recovery recalculated from the permeate composition and flowrate, i.e. the one given to the Main Stream: deviates from the specified recovery if sum_i x_i^P differs from 1
            # not sure if we want to keep that:
            #recalculated_recovery = (stage_cut
            #                         *
            #                         permeate_mol_fraction[key_species].unit['-']
            #                         /
            #                         sum(mol_fraction.unit['-'] for mol_fraction in permeate_mol_fraction.values())
            #                         /
            #                         inlet_mol_fraction[key_species].unit['-'])
            #if not np.allclose(recalculated_recovery, recovery, rtol=1e-9, atol=0):
            #    print(f'Warning: in year {year}, the recovery of {key_species} recalculated from the permeate deviates from the specified recovery ({recovery}) by up to {np.max(np.abs(recalculated_recovery - recovery)):.3e}. The membrane results may be inaccurate.')            


        if ('Is independent from year' in self.input_dict_resolved['Main Stream']) and (bool(self.input_dict_resolved['Main Stream']['Is independent from year']['Value'].unit['-']) is True):
            self.hourly_key_purity = {round(year): self.hourly_key_purity[0] for year in self.input_dict_resolved['Time']['Years']['Value']['Operation years relative'].unit['-']}
            self.hourly_separation_factor = {round(year): self.hourly_separation_factor[0] for year in self.input_dict_resolved['Time']['Years']['Value']['Operation years relative'].unit['-']}
            self.outlet_mass_fraction = {round(year): self.outlet_mass_fraction[0] for year in self.input_dict_resolved['Time']['Years']['Value']['Operation years relative'].unit['-']}
            self.outlet_enthalpy = {round(year): self.outlet_enthalpy[0] for year in self.input_dict_resolved['Time']['Years']['Value']['Operation years relative'].unit['-']}
            self.hourly_mass_flow = {round(year): self.hourly_mass_flow[0] for year in self.input_dict_resolved['Time']['Years']['Value']['Operation years relative'].unit['-']}

        self.membrane_area = Quantity(float(membrane_sizing_area_m2), 'm2')

@njit
def membrane_function(stage_cut, relative_permeance, inlet_mol_fraction, auxiliary_stage_cut_slope, auxiliary_stage_cut_offset):
    ''' The raw equation would be sum_i x_i^P(theta) = 1
    however we solve 1/sum_i x_i^P(theta) = 1 because it is expected to behave better in terms of numerical resolution.
    so the residual function is 
    f(theta) = 1 / sum_i x_i^P(theta) - 1'''
    return 1 / np.sum(relative_permeance * inlet_mol_fraction / (auxiliary_stage_cut_slope * stage_cut + auxiliary_stage_cut_offset)) - 1

@njit
def membrane_derivative(stage_cut, relative_permeance, inlet_mol_fraction, auxiliary_stage_cut_slope, auxiliary_stage_cut_offset):
    '''df/dtheta = -S' / S^2, with S = sum_i x_i^P(theta)'''
    denominator = auxiliary_stage_cut_slope * stage_cut + auxiliary_stage_cut_offset
    permeate_mol_fraction_sum = np.sum(relative_permeance * inlet_mol_fraction / denominator)
    return np.sum(relative_permeance * inlet_mol_fraction * auxiliary_stage_cut_slope / denominator**2) / permeate_mol_fraction_sum**2

@njit
def solve_stage_cut(inlet_mol_fraction, relative_permeance, auxiliary_stage_cut_slope, auxiliary_stage_cut_offset, minimum_stage_cut):
    '''Hourly stage cut, root of f on [minimum_stage_cut, 1), starting from minimum_stage_cut.
    inlet_mol_fraction is a 2D array (hours, species), the other arrays are indexed by species.
    '''
    stage_cut = np.empty(inlet_mol_fraction.shape[0])
    for hour in range(inlet_mol_fraction.shape[0]):
        stage_cut[hour] = bounded_newton(membrane_function, membrane_derivative, minimum_stage_cut, 1., minimum_stage_cut,
                                         (relative_permeance, inlet_mol_fraction[hour], auxiliary_stage_cut_slope, auxiliary_stage_cut_offset))
    return stage_cut
