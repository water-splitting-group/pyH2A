from pyH2A.Utilities.IO import input_resolver_function, output_inserter_function
from pyH2A.Utilities.Unit_Handler.quantity import Quantity
from pyH2A.Utilities.Flow import Flow
import numpy as np

class Battery_Plugin:
    '''Simulation of electricity storage using a battery.
    Simulation assumes that battery is charged and completely discharged every day.
    (no electricity storage across days, only one discharge per day, not multiple ones).

    Parameters
    ----------
    Time > Years > Value : dict
        Dictionary containing plant life time-related quantities
    Power Generation > Available energy (daily) > Value : dict
        Available energy, daily basis, dictionary of years.
    Battery > Design capacity > Value : float
        Full design capacity of battery.
    Battery > Lowest discharge level > Value : float
        Lowest level to which battery can be discharged. Dimensionless value between 0 and 1.
    Battery > Capacity loss per year > Value : float
        Loss of capacity per year. Dimensionless value > 0.
    Battery > Round trip efficiency > Value : float
        Round trip efficiency of battery. Dimensionless value between 0 and 1.
    
    Returns
    -------
    Power Generation > Stored energy (daily) > Value : dict
        Energy stored in battery daily (dictionary of years).
    Power Generation > Available energy (daily) > Value : dict
        Available energy, daily basis, dictionary of years - power which 
        has not been stored in battery
    Power Generation > Available energy (hourly) > Value : float
        Available energy (hourly) is set to zero, since available power is now 
        only in daily format. 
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
            
            "Battery": {
                "Input electricity": {"Value": {"type": {Flow,}, "carrier": "electricity"}, "Unit": {"dimension": "power"}, "optional": False},
                "Design capacity": { 
                    "Value": {
                        "type": {int, float,},
                        "bounds": (0, None),
                    },
                    "Unit": {
                        "dimension": "energy",
                    },                    
                    "optional": False,
                    "description": "Full design capacity of battery."
                },
                "Lowest discharge level": {
                    "Value": {
                        "type": {int, float,},
                        "bounds": (0, 1),
                    },
                    "Unit": {
                        "dimension": "dimensionless",
                    },                    
                    "optional": False,
                    "description": "Lowest level to which battery can be discharged."
                },
                "Capacity loss per year": {
                    "Value": {
                        "type": {int, float,},
                        "bounds": (0, 1),
                    },
                    "Unit": {
                        "dimension": "dimensionless",
                    },                    
                    "optional": False,
                    "description": "Loss of capacity per year."
                },
                "Round trip efficiency": {
                    "Value": {
                        "type": {int, float,},
                        "bounds": (0, 1),
                    },
                    "Unit": {
                        "dimension": "dimensionless",
                    },                    
                    "optional": False,
                    "description": "Round trip efficiency of battery."
                },  
                "Energy density": {
                    "Value": {
                        "type": {int, float,},
                        "bounds": (0, None),
                    },
                    "Unit": {
                        "dimension": "energy / mass",
                    },                    
                    "optional": True,
                    "description": "Energy density of battery."
                },
                "Lifetime": {
                    "Value": {
                        "type": {int, float,},
                        "bounds": (0, None),
                    },
                    "Unit": {
                        "dimension": "time",
                    },                    
                    "optional": True,
                    "description": "Lifetime of battery (on a regular time basis, not usage basis)."
                },
            } 
        }

        self.output_dict = {
            "Battery": {
                "Output electricity": {"Value": {"inserted_value": "output_electricity", "type": {Flow,}}, "optional": False},
                "Unused electricity": {"Value": {"inserted_value": "unused_electricity", "type": {Flow,}}, "optional": False},
                "Initial battery mass": {
                    "Value": {
                        "inserted_value": "battery_mass",
                        "type": {float, int},
                        "dimension": "mass",
                    },
                    "description": "Initial mass of battery (not including replacements)",
                    "optional": True,
                },
                "Lifetime battery mass": {
                    "Value": {
                        "inserted_value": "lifetime_battery_mass",
                        "type": {float, int},
                        "dimension": "mass",
                    },
                    "description": "Lifetime mass of the battery system (including replacements)",
                    "optional": True,
                }
            },
            
        }

    def _run(self, dcf):
        self.input_dict_resolved = input_resolver_function(self.input_dict, dcf, 'Battery_Plugin')

        self.calculate_electricity_storage()

        if 'Energy density' and 'Lifetime' in self.input_dict_resolved['Battery']:
            self.calculate_battery_mass()
        
        output_inserter_function(self.output_dict, self, dcf, 'Battery_Plugin')            

    def calculate_electricity_storage(self):
        '''Using hourly energy generation data and electrolyzer parameters,
        H2 production is calculated.
        '''
        years = self.input_dict_resolved['Time']['Years']['Value']['Operation years relative'].unit['-']
        available = self.input_dict_resolved['Battery']['Input electricity']['Value'].average_over(365)
        capacity, _ = self.calculate_battery_capacity(years[:, np.newaxis])

        stored = np.minimum(available.rate.unit['W'], capacity / 86400)
        efficiency = self.input_dict_resolved['Battery']['Round trip efficiency']['Value'].unit['-']

        self.output_electricity = available.with_rate(stored * efficiency)
        self.unused_electricity = available.with_rate(available.rate.unit['W'] - stored)

    def calculate_battery_capacity(self, year):

        capacity_decrease = (1. - self.input_dict_resolved['Battery']['Capacity loss per year']['Value'].unit['-'] ) ** year
        nominal_capacity = self.input_dict_resolved['Battery']['Design capacity']['Value'].unit['J'] * (1. - self.input_dict_resolved['Battery']['Lowest discharge level']['Value'].unit['-'])

        capacity = nominal_capacity * capacity_decrease

        return capacity, capacity_decrease

    def calculate_battery_mass(self):
        '''Calculates the mass of the battery based on the energy density and design capacity
        as well as the lifetime battery mass based on the number of replacements.

        ### DISCLAIMER ###
        ### The replacement calculation is only approximate and for testing
        ### The capacity loss continues even after battery replacement and does not reset
        ### introducing a systematic error in the calculation - not to be used for 
        ### actual calculations
        '''

        plant_lifetime_years = len(self.input_dict_resolved['Time']['Years']['Value']['Operation years'].unit['-'])
        number_of_replacements = np.ceil(plant_lifetime_years /
                                         self.input_dict_resolved['Battery']['Lifetime']['Value'].unit['year'])

        self.battery_mass = Quantity(self.input_dict_resolved['Battery']['Design capacity']['Value'].unit['J'] 
                                     / self.input_dict_resolved['Battery']['Energy density']['Value'].unit['J/kg'],
                                     'kg')
        self.lifetime_battery_mass = Quantity(self.battery_mass.unit['kg']
                                              * number_of_replacements,
                                              'kg')





