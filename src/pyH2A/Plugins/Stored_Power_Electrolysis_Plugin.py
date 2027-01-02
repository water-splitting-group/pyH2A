from pyH2A.Utilities.input_modification import daily_to_yearly_power
from pyH2A.Plugins.Electrolyzer_Plugin import (MOLAR_RATIO_WATER, calculate_electrolyzer_power_demand, 
                                               calculate_hydrogen_production, 
                                               calculate_stack_replacement,
                                               calculate_number_of_units)
from pyH2A.Utilities.IO import input_resolver_function, output_inserter_function
from pyH2A.Utilities.Unit_Handler.quantity import Quantity
from pyH2A.Utilities.Flow import Flow, Material_Flow
import numpy as np

class Stored_Power_Electrolysis_Plugin:
    '''Simulation of hydrogen production using electrolysis.

    Parameters
    ----------
    Time > Years > Value : dict
        Dictionary containing plant life time-related quantities    
    Electrolysis Using Stored Power > Fraction of stored power used for electrolysis > Value : float
        Fraction of stored power used for electrolysis.
    Electrolyzer > Nominal power > Value : float
        Nominal power of electrolyzer.
    Electrolyzer > Power requirement increase per year > Value : float
        Electrolyzer power requirement increase per year due to stack degradation. 
        Dimensionless value > 0. Increase calculated as: (1 + increase per year) ^ year.
    Electrolyzer > Minimum capacity > Value : float
        Minimum capacity required for electrolyzer operation. Dimensionless value between 0 and 1.
    Electrolyzer > Hydrogen yield per unit energy > Value : float
        Electrical conversion efficiency of electrolyzer in (mass H2)/energy.
    Electrolyzer > Replacement time > Value : float
        Operating time in hours before stack replacement of electrolyzer is required.
    Electrolyzer > Yearly operation data > Year_Value : nd.array
        Yearly operation data of electrolyzer : year.
    Electrolyzer > Yearly operation data > Production_Value : nd.array
        Yearly operation data of electrolyzer : H2 produced during the year.
    Electrolyzer > Yearly operation data > Duration_Value : nd.array
        Yearly operation data of electrolyzer : duration of operation during the year.                
    Electrolyzer > H2 production (yearly) > Value : nd.array
        Yearly hydrogen production.
    Power Generation > Stored energy (daily) > Value : dict
        Energy stored in battery daily (dictionary of years).

    Returns
    -------
    Technical Operating Parameters and Specifications > Design output by year > Value : nd.array
        Design output of H2 calculated from installed electrolysis power capacity and hourly power generation data.
    Electrolyzer > Actual stack replacement time > Value : float
        Actual stack replacement time, calculated from replacement time and operation data.
    Power Consumption > Stored energy electrolysis (yearly) > Value : nd.array
        Electricity demand of electrolysis using stored energy per year.
    Power Consumption > Stored energy electrolysis (yearly) > Type : str
        Type of power consumer, type is 'on_demand' (only uses stored power).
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
            "Electrolysis Using Stored Power": {
                "Input electricity": {"Value": {"type": {Flow,}, "carrier": "electricity"}, "Unit": {"dimension": "power"}, "optional": False},
                "Fraction of stored power used for electrolysis": {
                    "Value": {
                        "type": {float},
                        "bounds": (0, 1) 
                    },
                    "Unit": {
                        "dimension": "dimensionless"
                    },
                    "optional": False,
                    "description": "Fraction of stored power used for electrolysis."
                }
            },
            "Electrolyzer": {
                "Nominal power": {
                    "Value": {
                        "type": {float},
                        "bounds": (0, None)
                    },
                    "Unit": {
                        "dimension": "power"
                    },
                    "optional": False,
                    "description": "Nominal power of electrolyzer."
                },
                "Unit nominal power": {
                    "Value": {
                        "type": {int,float,},
                        "bounds": (0, None),
                    },
                    "Unit": {
                        "dimension": "power",
                    },
                    "optional": True,
                    "description": "Nominal power of one electrolyzer unit, used to calculate the number of electrolyzers and stacks."
                },
                "Power requirement increase per year": {
                    "Value": {
                        "type": {float},
                        "bounds": (0, None)
                    },
                    "Unit": {
                        "dimension": "dimensionless"
                    },
                    "optional": False,
                    "description": "Electrolyzer power requirement increase per year due to stack degradation. Percentage or value > 0. Increase calculated as: (1 + increase per year) ^ year."
                },
                "Minimum capacity": {
                    "Value": {
                        "type": {float},
                        "bounds": (0, 1)
                    },
                    "Unit": {
                        "dimension": "dimensionless"
                    },
                    "optional": False,
                    "description": "Minimum capacity required for electrolyzer operation. Percentage or value between 0 and 1."
                },
                "Hydrogen yield per unit energy": {
                    "Value": {
                        "type": {float},
                        "bounds": (0, None)
                    },
                    "Unit": {
                        "dimension": "mass / energy"
                    },
                    "optional": False,
                    "description": "Electrical conversion efficiency of electrolyzer in mass(H2)/energy(electrical)."
                },
                "Replacement time": {
                    "Value": {
                        "type": {float},
                        "bounds": (0, None)
                    },
                    "Unit": {
                        "dimension": "time"
                    },
                    "optional": False,
                    "description": "Operating time before stack replacement of electrolyzer is required."
                },
                "Yearly operation data": {
                    "Year_Value": {
                        "type": {np.ndarray},
                        "bounds": (0, None)
                    },
                    "Year_Unit": {
                        "dimension": "dimensionless"
                    },
                    "Production_Value": {
                        "type": {np.ndarray},
                        "bounds": (0, None)
                    },
                    "Production_Unit": {
                        "dimension": "mass"
                    },   
                    "Duration_Value": {
                        "type": {np.ndarray},
                        "bounds": (0, None)
                    },
                    "Duration_Unit": {
                        "dimension": "time"
                    },                     
                    "optional": False,
                    "description": "Yearly operation data of electrolyzer: year, H2 produced and duration of operation"
                },          
                
            },
            
        }

        self.output_dict = {
            "Electrolyzer": {
                "Actual stack replacement time": {
                    "Value": {
                        "inserted_value": "replacement_frequency",
                        "type": {float,int},
                        "dimension": "time",
                    },
                    "description": "Actual stack replacement time, \
                            calculated from replacement time and operation data."
                },
                "Number of stacks": {
                    "Value": {
                        "inserted_value": "number_of_stacks",
                        "type": {int, float,},
                        "dimension": "dimensionless",
                    },
                    "optional": True,
                    "description": "Number of electrolyzer stacks required for the system, whole lifetime."
                },
                

            },
            "Electrolysis Using Stored Power": {"Output hydrogen": {"Value": {"inserted_value": "output_hydrogen", "type": {Flow,}}, "optional": False}, "Unused electricity": {"Value": {"inserted_value": "unused_electricity", "type": {Flow,}}, "optional": False}, "Required water": {"Value": {"inserted_value": "required_water", "type": {Flow,}}, "optional": False},},
        }

    def _run(self, dcf):
        self.input_dict_resolved = input_resolver_function(self.input_dict, dcf, 'Stored_Power_Electrolysis_Plugin')

        self.calculate_H2_production()
        self.on_demand = "on_demand"

        (self.replacement_frequency, 
         self.number_of_replacements) = calculate_stack_replacement(self.operation_hours, # operation hours being for each year, the result is in years between replacement
                                                        self.input_dict_resolved['Electrolyzer']['Replacement time']['Value'].unit['h']) 

        if 'Unit nominal power' in self.input_dict_resolved['Electrolyzer']:
            (self.number_of_units, 
             self.number_of_stacks) = calculate_number_of_units(self.input_dict_resolved['Electrolyzer']['Unit nominal power']['Value'],
                                      self.input_dict_resolved['Electrolyzer']['Nominal power']['Value'],
                                      self.number_of_replacements)

        output_inserter_function(self.output_dict, self, dcf, 'Stored_Power_Electrolysis_Plugin') 

    def calculate_H2_production(self):
        '''
        '''

        SECONDS_IN_A_YEAR = 8760*3600

        remaining_run_time_per_year_in_seconds = SECONDS_IN_A_YEAR - self.input_dict_resolved['Electrolyzer']['Yearly operation data']['Duration_Value'].unit['s']
        
        (electrolyzer_power_demand, 
               power_increase_ratio) = calculate_electrolyzer_power_demand(
                                                self.input_dict_resolved['Electrolyzer']['Power requirement increase per year']['Value'].unit['-'],
                                                self.input_dict_resolved['Electrolyzer']['Nominal power']['Value'].unit['W'],
                                                self.input_dict_resolved['Time']['Years']['Value']['Operation years relative'].unit['-'])

        maximum_consumable_energy = remaining_run_time_per_year_in_seconds * electrolyzer_power_demand # result in Joules

        table = self.input_dict_resolved['Electrolysis Using Stored Power']
        number_of_years = len(electrolyzer_power_demand)
        stored = table['Input electricity']['Value'].average_over(1)
        stored_energy = stored.yearly_amount(number_of_years)
        fraction = table['Fraction of stored power used for electrolysis']['Value'].unit['-']
        consumed = np.minimum(maximum_consumable_energy, stored_energy * fraction)

        hydrogen = calculate_hydrogen_production(
            consumed,
            self.input_dict_resolved['Electrolyzer']['Hydrogen yield per unit energy']['Value'].unit['kg/J'],
            power_increase_ratio,
        )
        hydrogen_rate = hydrogen[:, np.newaxis] / SECONDS_IN_A_YEAR

        self.output_hydrogen = Material_Flow(
            'material', Quantity(hydrogen_rate, 'kg/s'), composition = {'H2': 1.}, phase = 'V')
        self.required_water = Material_Flow(
            'material', Quantity(hydrogen_rate * MOLAR_RATIO_WATER, 'kg/s'), composition = {'H2O': 1.})
        self.unused_electricity = stored.with_rate(
            (stored_energy - consumed)[:, np.newaxis] / SECONDS_IN_A_YEAR)

        self.operation_hours = Quantity(
            consumed / 3600 / electrolyzer_power_demand
            + self.input_dict_resolved['Electrolyzer']['Yearly operation data']['Duration_Value'].unit['h'],
            'h')
