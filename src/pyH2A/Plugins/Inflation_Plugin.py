from pyH2A.Utilities.input_modification import read_textfile
from pyH2A.Utilities.IO import input_resolver_function, output_inserter_function
from pyH2A.Utilities.Unit_Handler.quantity import Quantity
import numpy as np


def calculate_inflator(file_name: str,
                       financial_input_values: dict,
                       target_year_key: str,
                       source_year_key: str) -> float:
    '''Calculate the ratio of a price index between two years.

    Parameters
    ----------
    file_name : str
        Name of the file with the price index in `pyH2A.Lookup_Tables`.
    financial_input_values : dict
        Resolved `Financial Input Values` table.
    target_year_key : str
        Row with the year to which prices are converted.
    source_year_key : str
        Row with the year from which prices are converted.

    Returns
    -------
    inflator : float
        Price index of the target year divided by the one of the source
        year.

    Raises
    ------
    ValueError
        If the price index has no value for one of the years.

    Examples
    --------
    With 2015 as reference year and 2005 as basis year:

    >>> calculate_inflator('Labor_Index.csv',
    ...                    financial_input_values,
    ...                    'Reference year',
    ...                    'Basis year')
    1.1059989832231825
    '''

    price_index = read_textfile(f'pyH2A.Lookup_Tables~{file_name}', delimiter = '\t')
    years = price_index[:, 0]
    values = []

    for key in (target_year_key, source_year_key):
        year = financial_input_values[key]['Value'].unit['-']

        if year not in years:
            raise ValueError(f"'Financial Input Values > {key} > Value' is {year:g}, but "
                             f"{file_name} only contains the years {years[0]:.0f} to "
                             f"{years[-1]:.0f}.")

        values.append(price_index[years == year, 1][0])

    return values[0] / values[1]


class Inflation_Plugin:
    '''Generation of a the necessary inflation-related quantities for other plugins.

    Parameters
    ----------
    Financial Input Values > Inflation rate > Value : int or float
        Inflation factor.
    Financial Input Values > Current year for capital costs > Value : int or float
        Year to which capital costs are converted with the plant cost index. Has to be between
        1992 and 2016.
    Financial Input Values > Basis year > Value : int or float
        Year in whose prices the costs are given. Has to be between 1992 and 2016.
    Financial Input Values > Reference year > Value : int or float
        Year to which all costs are converted. Has to be between 1992 and 2016.
    Time > Years > Value : dict
        Dictionary containing all time-related quantities.                              
    
    Returns
    -------
    Inflation > Inflation factor full > Value : nd.array
       Array containing the inflation factor for each year of the plant life, including construction and production.
    Inflation > Inflation correction > Value : float
       Correction factor applied to the inflation factors, to account for the time ofset between reference year and startup year.
    Inflation > CEPCI inflator > Value : float
       CEPCI inflation factor.
    Inflation > CI inflator > Value : float
       CI inflation factor.
    Inflation > Combined inflator > Value : float
       Product of CEPCI and CI inflation factors.
    Inflation > Labor inflator > Value : float
       Cost of labor inflation factor.
    Inflation > Chemical inflator > Value : float
       Cost of chemicals inflation factor.                                   
    '''
    def __init__(self, dcf, print_info, run = True):
        self._set_up(dcf)
        if run:
            self._run(dcf)

    def _set_up(self, dcf):

        self.functional_unit = dcf.functional_unit

        self.input_dict = {
            "Financial Input Values": {
                "Inflation rate": {
                    "Value": {
                        "type": {int, float},
                        "bounds": (0, None),
                    },
                    "Unit": {
                        "dimension": "dimensionless",
                    },
                    "optional": False,
                    "description": "inflation factor"
                },
                "Current year for capital costs": {
                    "Value": {
                        "type": {int, float},
                        "bounds": (0, None),
                    },
                    "Unit": {
                        "dimension": "dimensionless",
                    },
                    "optional": False,
                    "description": "Year to which capital costs are converted with the plant cost index. "
                                   "Has to be between 1992 and 2016."
                },     
                "Basis year": {
                    "Value": {
                        "type": {int, float},
                        "bounds": (0, None),
                    },
                    "Unit": {
                        "dimension": "dimensionless",
                    },
                    "optional": False,
                    "description": "Year in whose prices the costs are given. Has to be between 1992 and 2016."
                },    
                "Reference year": {
                    "Value": {
                        "type": {int, float},
                        "bounds": (0, None),
                    },
                    "Unit": {
                        "dimension": "dimensionless",
                    },
                    "optional": False,
                    "description": "Year to which all costs are converted. Has to be between 1992 and 2016."
                },                       
            },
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
        }

        self.output_dict = {
            "Inflation": {
                "Inflation factor full": {
                    "Value": {
                        "inserted_value": "inflation_factor_full",
                        "type": {np.ndarray},
        				"dimension": "dimensionless",                     
                    },
                    "optional": False,
                    "description": "Array containing the inflation factor for each year of the plant life, including construction and production"
                },                 
                "Inflation correction": {
                    "Value": {
                        "inserted_value": "inflation_correction",
                        "type": {float},
        				"dimension": "dimensionless",                     
                    },
                    "optional": False,
                    "description":"Correction factor applied to the inflation factors, to account for the time ofset between reference year and startup year"
                },      
                "CEPCI inflator": {
                    "Value": {
                        "inserted_value": "cepci_inflator",
                        "type": {float},
        				"dimension": "dimensionless",                     
                    },
                    "optional": False,
                    "description": "CEPCI inflation factor"
                },  
                "CI inflator": {
                    "Value": {
                        "inserted_value": "ci_inflator",
                        "type": {float},
        				"dimension": "dimensionless",                     
                    },
                    "optional": False,
                    "description": "CI inflation factor"
                }, 
                "Combined inflator": {
                    "Value": {
                        "inserted_value": "combined_inflator",
                        "type": {float},
        				"dimension": "dimensionless",               
                    },
                    "optional": False,
                    "description": "Product of CEPCI and CI inflation factors"                  
                }, 
                "Labor inflator": {
                    "Value": {
                        "inserted_value": "labor_inflator",
                        "type": {float},
        				"dimension": "dimensionless",                     
                    },
                    "optional": False,
                    "description": "Cost of labor inflation factor"                  
                }, 
                "Chemical inflator": {
                    "Value": {
                        "inserted_value": "chemical_inflator",
                        "type": {float},
        				"dimension": "dimensionless",                     
                    },
                    "optional": False,
                    "description": "Cost of chemicals inflation factor"                  
                },                                                      
            }
        }

    def _run(self, dcf):
        self.input_dict_resolved = input_resolver_function(self.input_dict, dcf, 'Inflation_Plugin')

        self.inflation()

        output_inserter_function(self.output_dict,self,dcf,'Inflation_Plugin')

    def inflation(self):
        finance_dict = self.input_dict_resolved['Financial Input Values']

        cepci_inflator = calculate_inflator('Plant_Cost_Index.csv',
                                            finance_dict,
                                            'Current year for capital costs',
                                            'Basis year')
        ci_inflator = calculate_inflator('GDP_Implicit_Deflator_Price_Index.csv',
                                         finance_dict,
                                         'Reference year',
                                         'Current year for capital costs')
        labor_inflator = calculate_inflator('Labor_Index.csv',
                                            finance_dict,
                                            'Reference year',
                                            'Basis year')
        chemical_inflator = calculate_inflator('SRI_Chemical_Price_Index.csv',
                                               finance_dict,
                                               'Reference year',
                                               'Basis year')

        # Calculate the inflation factor
        inflation_rate = 1 + finance_dict['Inflation rate']['Value'].unit['-']

        # Calculate the different inflation factors and create corresponding Quantity objects and attributes
        self.inflation_factor_full = Quantity(inflation_rate 
                                              ** self.input_dict_resolved['Time']['Years']['Value']['Plant years relative'].unit['-'], 
                                    '-')
        self.inflation_correction = Quantity(inflation_rate 
                                             ** self.input_dict_resolved['Time']['Years']['Value']['Startup time offset'].unit['-'], 
                                    '-')
        self.cepci_inflator = Quantity(cepci_inflator, '-')
        self.ci_inflator = Quantity(ci_inflator, '-')
        self.combined_inflator = Quantity(cepci_inflator * ci_inflator, '-')
        self.labor_inflator = Quantity(labor_inflator, '-')
        self.chemical_inflator = Quantity(chemical_inflator, '-')
