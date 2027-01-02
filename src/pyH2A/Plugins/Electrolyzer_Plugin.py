from pyH2A.Utilities.input_modification import hourly_to_daily_power
from pyH2A.Utilities.IO import input_resolver_function, output_inserter_function
from pyH2A.Utilities.Unit_Handler.quantity import Quantity
from pyH2A.Utilities.Flow import Flow, Material_Flow
import numpy as np

MOLAR_RATIO_WATER = 18.01528 / 2.016

class Electrolyzer_Plugin:
    '''Simulation of hydrogen production using electrolysis.

    Parameters
    ----------
    Time > Years > Value : dict
        Dictionary containing plant life time-related quantities
    Electrolyzer > Nominal power > Value : float
        Nominal power of electrolyzer.
    Electrolyzer > Power requirement increase per year > Value : float
        Electrolyzer power requirement increase per year due to stack degradation. 
        Dimensioless value > 0. Increase calculated as: (1 + increase per year) ^ year.
    Electrolyzer > Minimum capacity > Value : float
        Minimum capacity required for electrolyzer operation. Dimensionless value between 0 and 1.
    Electrolyzer > Hydrogen yield per unit energy > Value : float
        Electrical conversion efficiency of electrolyzer in (mass H2)/energy.
    Electrolyzer > Replacement time > Value : float
        Operating time before stack replacement of electrolyzer is required.
    Power Generation > Available energy (hourly) > Value : dict
        Available energy, hourly basis, dictionary of years.

    Returns
    -------
    Technical Operating Parameters and Specifications > Design output by year > Value : nd.array
        Design output by year calculated from installed 
        electrolysis power capacity and hourly power generation data.
    Technical Operating Parameters and Specifications >	Operating capacity factor > Value : float
        Operating capacity factor is set to 1.
    Electrolyzer > Actual stack replacement time > Value : float
        Actual stack replacement time, calculated from replacement time and operation data.
    Electrolyzer > Yearly operation data > Year_Value : nd.array
        Yearly operation data of electrolyzer : year.
    Electrolyzer > Yearly operation data > Production_Value : nd.array
        Yearly operation data of electrolyzer : H2 produced during the year.
    Electrolyzer > Yearly operation data > Duration_Value : nd.array
        Yearly operation data of electrolyzer : duration of operation during the year.                
    Electrolyzer > H2 production (yearly) > Value : nd.array
        Yearly hydrogen production.
    Power Generation > Available energy (hourly) > Value : dict
        Available energy (hourly) after subtracting power consumed by electrolyzer. 
        (dictionary of years).
    Power Generation > Available energy (daily) > Value : dict
        Available power (daily) after subtracting power consumed by electrolyzer.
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
            "Electrolyzer": {
                "Input electricity": {"Value": {"type": {Flow,}, "carrier": "electricity"}, "Unit": {"dimension": "power"}, "optional": False},
                "Nominal power": {
                    "Value": {
                        "type": {int,float,},
                        "bounds": (0, None),
                    },
                    "Unit": {
                        "dimension": "power",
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
                        "type": {int,float,},
                        "bounds": (0, None),
                    },
                    "Unit": {
                        "dimension": "dimensionless",
                    },
                    "optional": False,
                    "description": "Electrolyzer power requirement increase per year due to stack degradation.\
                            Percentage or value > 0. Increase calculated as: (1 + increase per year) ^ year."
                },
                "Minimum capacity": {
                    "Value": {
                        "type": {int,float,},
                        "bounds": (0, 1),
                    },
                    "Unit": {
                        "dimension": "dimensionless",
                    },
                    "optional": False,
                    "description": "Minimum capacity required for electrolyzer operation. Percentage or value between 0 and 1."
                },
                "Hydrogen yield per unit energy": {
                    "Value": {
                        "type": {int,float,},
                        "bounds": (0, None),
                    },
                    "Unit": {
                        "dimension": "mass / energy",
                    },
                    "optional": False,
                    "description": "Electrical conversion efficiency of electrolyzer in mass(H2)/energy(electrical)."
                },
                "Replacement time": {
                    "Value": {
                        "type": {int,float,},
                        "bounds": (0, None),
                    },
                    "Unit": {
                        "dimension": "time",
                    },
                    "optional": False,
                    "description": "Operating time before stack replacement of electrolyzer is required."
                },
            },
            
        }

        self.output_dict = {
            "Electrolyzer": {
                "Yearly operation data": {
                    "Year_Value": {
                        "inserted_value": "yearly_data_year",
                        "type": {np.ndarray,},
                        "dimension": "dimensionless", 
                    },
                    "Production_Value": {
                        "inserted_value": "yearly_data_production",
                        "type": {np.ndarray,},
                        "dimension": "mass", 
                    },  
                    "Duration_Value": {
                        "inserted_value": "yearly_data_duration",
                        "type": {np.ndarray,},
                        "dimension": "time", 
                    },                      
                    "optional": False,
                    "description": "Yearly operation data of electrolyzer: year, H2 produced, duration of operation."
                },
                "Output hydrogen": {"Value": {"inserted_value": "output_hydrogen", "type": {Flow,}}, "optional": False},
                "Unused electricity": {"Value": {"inserted_value": "unused_electricity", "type": {Flow,}}, "optional": False},
                "Required water": {"Value": {"inserted_value": "required_water", "type": {Flow,}}, "optional": False},
                "Actual stack replacement time": {
                    "Value": {
                        "inserted_value": "replacement_frequency",
                        "type": {int, float,},
                        "dimension": "time",
                    },
                    "description": "Actual stack replacement time, \
                            calculated from replacement time and operation data."
                },
                "Number of units": {
                    "Value": {
                        "inserted_value": "number_of_units",
                        "type": {int, float,},
                        "dimension": "dimensionless",
                    },
                    "optional": True,
                    "description": "Number of electrolyzer units required for the system."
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
            
        }

    def _run(self, dcf):
        self.input_dict_resolved = input_resolver_function(self.input_dict, dcf, 'Electrolyzer_Plugin')

        self.calculate_H2_production()
        (self.replacement_frequency, 
         self.number_of_replacements) = calculate_stack_replacement(self.yearly_data_duration, 
                                        self.input_dict_resolved['Electrolyzer']['Replacement time']['Value'].unit['h'])

        if 'Unit nominal power' in self.input_dict_resolved['Electrolyzer']:
            (self.number_of_units, 
             self.number_of_stacks) = calculate_number_of_units(self.input_dict_resolved['Electrolyzer']['Unit nominal power']['Value'],
                                      self.input_dict_resolved['Electrolyzer']['Nominal power']['Value'],
                                      self.number_of_replacements)

        output_inserter_function(self.output_dict, self, dcf, 'Electrolyzer_Plugin') 

    def calculate_H2_production(self):
        '''Using hourly power generation data and electrolyzer parameters,
        H2 production is calculated.
        '''

        electrolyzer = self.input_dict_resolved['Electrolyzer']
        years = self.input_dict_resolved['Time']['Years']['Value']['Operation years relative'].unit['-']
        available = electrolyzer['Input electricity']['Value']

        demand, increase = calculate_electrolyzer_power_demand(
            electrolyzer['Power requirement increase per year']['Value'].unit['-'],
            electrolyzer['Nominal power']['Value'].unit['W'],
            years[:, np.newaxis],
        )
        consumed = np.minimum(available.rate.unit['W'], demand)
        is_running = consumed / demand > electrolyzer['Minimum capacity']['Value'].unit['-']
        consumed = consumed * is_running
        hydrogen = calculate_hydrogen_production(
            consumed,
            electrolyzer['Hydrogen yield per unit energy']['Value'].unit['kg/J'],
            increase,
        )

        self.output_hydrogen = Material_Flow(
            'material', Quantity(hydrogen, 'kg/s'), composition = {'H2': 1.}, phase = 'V')
        self.required_water = Material_Flow(
            'material', Quantity(hydrogen * MOLAR_RATIO_WATER, 'kg/s'), composition = {'H2O': 1.})
        self.unused_electricity = available.with_rate(available.rate.unit['W'] - consumed)

        self.yearly_data_year = Quantity(years, '-')
        self.yearly_data_production = Quantity(hydrogen.sum(axis = 1) * 3600, 'kg')
        self.yearly_data_duration = Quantity(is_running.sum(axis = 1) * 1., 'h')

def calculate_electrolyzer_power_demand(power_requirement_increase, nominal_power, year):
    '''Calculation of yearly increase in electrolyzer power demand.
    '''

    increase = (1. + power_requirement_increase) ** year
    demand = increase * nominal_power

    return demand, increase

def calculate_hydrogen_production(energy_consumption, conversion_efficiency, power_increase_ratio):
    '''Calculation of hydrogen production based on power consumption, conversion efficiency 
    and power increase.
    '''

    h2_production = energy_consumption * conversion_efficiency / power_increase_ratio

    return h2_production

def calculate_stack_replacement(operation_hours, replacement_time):
    '''Calculation of stack replacement frequency for electrolyzer.
    '''

    cumulative_running_time = np.cumsum(operation_hours.unit['h']) # operation_hours is a Quantity
    stack_usage = cumulative_running_time / replacement_time

    number_of_replacements = np.floor_divide(stack_usage[-1], 1)
    replacement_frequency = len(stack_usage) / (number_of_replacements + 1.)

    return Quantity(replacement_frequency, 'year'), Quantity(number_of_replacements, '-') # the inputs being : (hours of operation in the year, hours of operation before replacement), 
                                                   # the result corresponds to the number of years between replacements

def calculate_number_of_units(unit_nominal_power, 
                              nominal_power, 
                              number_of_replacements):
    '''Calculation of number of electrolyzer BOP units and stacks.
    '''

    number_of_units = Quantity(np.ceil(nominal_power.unit['W'] 
                                       / unit_nominal_power.unit['W']), 
                               '-')
    number_of_stacks = Quantity(number_of_units.unit['-']
                                * (1 + number_of_replacements.unit['-']),
                                '-')

    return number_of_units, number_of_stacks