from pyH2A.Utilities.IO import input_resolver_function, output_inserter_function
from pyH2A.Utilities.Unit_Handler.quantity import Quantity
import numpy as np

class Replacement_Plugin:
	'''Calculating yearly overall replacement costs based on one-time replacement costs and frequency.

	Parameters
	----------
    Time > Years > Value : dict
        Dictionary containing plant life time-related quantities
	Inflation > Inflation correction > Value : float
		Inflation correction accounting for startup year offset
	Inflation > Inflation factor full > Value : nd.array
		Inflation factor of each year
	Inflation > Combined inflator > Value : float
		Combined inflation factor				
	Planned Replacement > [...] > Frequency : float
		Replacement frequency of [...]. 
		Iteration over all entries in `Planned Replacement` table. 
	Planned Replacement > [...] > Cost : float
		One-time replacement cost of [...].
		Iteration over all entries in `Planned Replacement` table. 
	[...] Unplanned Replacement [...] >> Value : float
		``sum_all_tables()`` is used.

	Returns
	-------
	[...] Unplanned Replacement [...] > Summed total > Value : float
		Summed total for each individual table in "Unplanned Replacement" group.
	Unplanned Replacement > Summed group total > Value : float
		Summed group total for all the tables in "Unplanned Replacement" group.		
	Unplanned Replacement > Contributions > Value : dict
		Contribution of each table to the total unplanned replacement costs,
		summed over the plant lifetime as they enter the cash flow.
	Replacement > Total > Value : ndarray
		Total inflated replacement costs (sum of `Planned Replacement` entries and
		unplanned replacement costs), set to zero for the years before the start of operation
		(i.e. during construction).
	Replacement > Contributions > Value : dict
		Contribution of each `Planned Replacement` entry and of unplanned replacement to the
		total replacement costs, summed over the plant lifetime as they enter the cash flow.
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
			"Inflation": {
				"Inflation correction": {
					"Value": {
						"type": {float,},
						"bounds": (0, None),
					},
					"Unit": {
						"dimension": "dimensionless",
					},
		   			"optional": False,
					"description": "Inflation correction accounting for startup year offset"
				},	
				"Inflation factor full": {
					"Value": {
						"type": {np.ndarray,},
						"bounds": (0, None),
					},
					"Unit": {
						"dimension": "dimensionless",
					},
		   			"optional": False,
					"description": "Inflation factor of each year"
				},	
				"Combined inflator": {
					"Value": {
						"type": {float,},
						"bounds": (0, None),
					},
					"Unit": {
						"dimension": "dimensionless",
					},
		   			"optional": False,
					"description": "Combined inflation factor"
				},	 
			},
			"Planned Replacement": {
				"<...>": {
					"Frequency_Value": {
						"type": {int, float,},
						"bounds": (0, None)
					},
					"Frequency_Unit": {
						"dimension": "time",
					},
					"Cost_Value": {
						"type": {int, float,},
						"bounds": (0, None)
					},		
					"Cost_Unit": {
						"dimension": "currency",
					},
		   			"optional": True,
					"description": "Replacement frequency and one-time replacement cost of <...>. ."
				},		
			},
			"<...> Unplanned Replacement <...>": {
				"<...>": {
					"Value": {
						"type": {int, float,},
						"bounds": (0, None),
					},
					"Unit": {
						"dimension": "currency",
					},
					"optional": True,
					"description": "Unplanned replacement costs. Can be provided for multiple entries under Unplanned Replacement, in which case they will be summed up to the total unplanned replacement costs."
				},
		        'sum_tables': {
		            'mode': 'all',
		            'arguments': {
		                'bottom_key': 'Value',
		                'middle_key_total_insertion': 'Summed total',
		                'middle_key_total_group_insertion': 'Summed group total',
		                'middle_key_contributions_insertion': 'Contributions',
		                'bottom_key_insertion': 'Value'
		            }
		        },			
			}
		}	

		self.output_dict = {
			"Replacement": {
				"Total": {
					"Value": {
						"inserted_value": "yearly_inflated",
						"type": {np.ndarray,},
						"dimension": "currency",
					},
					"optional": False,
					"description": "Total replacement costs for each year, "
								   "including both planned and unplanned replacement costs, "
								   "and corrected for inflation. Set to zero for the years before "
								   "the start of operation (i.e. during construction)."
				},
				"Contributions": {
					"Value": {
						"inserted_value": "contributions",
						"type": {dict,},
						"dimension": "currency",
					},
					"optional": False,
					"description": "Contributions of each entry in `Planned Replacement` and the summed total of `Unplanned Replacement`"
								   " to the total replacement costs, summed over the plant lifetime as they enter the cash flow (including inflation)."
				},
			},
			"Unplanned Replacement": {
				"Contributions": {
					"Value": {
						"inserted_value": "unplanned_contributions",
						"type": {dict,},
						"dimension": "currency",
					},
					"optional": False,
					"description": "Contribution of each table to the total unplanned replacement costs, summed over the plant lifetime as they enter the cash flow (including inflation)."
				},
			},
			"special_insertions":
		        {"sum_all_tables": {
		            "<...> Unplanned Replacement <...>": {
		                "Summed total": {
		                    "Value": {
		                        "type": {float},
								"dimension": "currency"
		                    },
		                    "optional": False,
		                    "description": "Summed total of unplanned replacement in each table"
		                },		
		            },
		            "Unplanned Replacement": {
						"Summed total" : {
							"Value": {
								"type": {float},
								"dimension": "currency"
							},
							"optional": False,
							"description": "Summed total of unplanned replacement costs for this table"
						},
		                "Summed group total": {
		                    "Value": {
		                        "type": {float},
								"dimension": "currency"
		                    },
		                    "optional": False,
		                    "description": "Summed total of unplanned replacement across all tables"
		                },
		            },
				},
			},
		}	

	def _run(self, dcf):
		self.input_dict_resolved = input_resolver_function(self.input_dict, dcf, 'Replacement_Plugin')
		
		# Initialize self.yearly as an array of zeros with the same length as the number of plant years to store yearly replacement costs.
		self.yearly = np.zeros_like(self.input_dict_resolved['Time']['Years']['Value']['Plant years relative'].unit['-'])

		# Initialize contributions
		self.contributions = {}
		self.contributions['Data'] = {}
		self.contributions['Table Group'] = 'Replacement Costs'

		self.calculate_yearly_multiplier()
		self.calculate_planned_replacement()
		self.calculate_unplanned_contributions()
		self.calculate_unplanned_replacement()
		self.calculate_total()

		output_inserter_function(self.output_dict, self, dcf, 'Replacement_Plugin') 
	
	def calculate_yearly_multiplier(self) -> None:
		'''Calculate the multiplier which converts the costs of each year to their value in the
		cash flow. It corrects for inflation and is zero before the start of operation (i.e. during
		construction), as no replacements are performed while the plant is not yet operational.
		'''

		inflation = self.input_dict_resolved['Inflation']
		start_idx = int(round(self.input_dict_resolved['Time']['Years']['Value']['Start index'].unit['-']))

		self.yearly_multiplier = (inflation['Inflation correction']['Value'].unit['-']
								  * inflation['Inflation factor full']['Value'].unit['-'])
		self.yearly_multiplier[:start_idx] = 0

	def calculate_planned_replacement(self):
		'''Calculation of yearly replacement costs by iterating over all entries of 
		`Planned Replacement`.
		'''

		for key in self.input_dict_resolved['Planned Replacement']:
			planned_replacement = Planned_Replacement(self.input_dict_resolved['Planned Replacement'][key], 
													  self.input_dict_resolved['Time']['Years']['Value']['Plant years relative'].unit['-'], 
													  self.input_dict_resolved['Inflation']['Combined inflator']['Value'].unit['-'])
			
			cost = planned_replacement.cost.unit['USD']
			years_idx = planned_replacement.years_idx

			self.yearly[years_idx] += cost
			self.contributions['Data'][key] = Quantity(cost * np.sum(self.yearly_multiplier[years_idx]), 'USD')

	def calculate_unplanned_contributions(self) -> None:
		'''Calculate the contribution of each `Unplanned Replacement` table to the cash flow, summed
		over all years.
		'''

		unplanned = self.input_dict_resolved['Unplanned Replacement']['Contributions']['Value']
		lifetime_multiplier = np.sum(self.yearly_multiplier)

		data = {}
		for table, yearly_cost in unplanned['Data'].items():
			data[table] = Quantity(yearly_cost.unit['USD'] * lifetime_multiplier, 'USD')

		self.unplanned_contributions = {
			'Data': data,
			'Total': Quantity(unplanned['Total'].unit['USD'] * lifetime_multiplier, 'USD'),
			'Table Group': 'Unplanned Replacement',
		}

	def calculate_unplanned_replacement(self):
		'''Calculating unplanned replacement costs, which occur in every year of operation.
		'''

		self.unplanned = self.input_dict_resolved['Unplanned Replacement']['Summed group total']['Value'] # Calculated by sum_tables
		start_idx = int(round(self.input_dict_resolved['Time']['Years']['Value']['Start index'].unit['-']))

		self.yearly[start_idx:] += self.unplanned.unit['USD']
		self.contributions['Data']['Unplanned Replacement'] = self.unplanned_contributions['Total']
	
	def calculate_total(self):
		'''Calculating total replacement costs for each year and their sum over the plant lifetime.
		'''

		yearly_inflated = self.yearly * self.yearly_multiplier

		self.yearly_inflated = Quantity(yearly_inflated, 'USD')
		self.contributions['Total'] = Quantity(np.sum(yearly_inflated), 'USD')

class Planned_Replacement:
	'''
	Individual planned replacement objects.

	Methods
	-------
	calculate_yearly_cost:
		Calculation of yearly costs from one-time cost and replacement frequency.
	'''

	def __init__(self, dictionary, plant_years_relative, combined_inflator):
		self.calculate_yearly_cost(dictionary, plant_years_relative, combined_inflator)
		
	def calculate_yearly_cost(self, dictionary, plant_years_relative, combined_inflator):
		'''Calculation of yearly replacement costs.

		Replacement costs are billed annually, replacements which are performed at a non-integer rate 
		are corrected using non_integer_correction. No costs are incurred if the replacement
		frequency is equal to or longer than the plant life.
		'''

		replacement_frequency = int(np.ceil(dictionary['Frequency_Value'].unit['year']))
		non_integer_correction = replacement_frequency / dictionary['Frequency_Value'].unit['year']
 
		self.cost = Quantity(dictionary['Cost_Value'].unit['USD'] 
					   		 * non_integer_correction 
							 * combined_inflator, 
					'USD')

		is_operating_long_enough = plant_years_relative >= replacement_frequency
		is_multiple_of_frequency = plant_years_relative % replacement_frequency == 0
		self.years_idx = np.flatnonzero(is_operating_long_enough & is_multiple_of_frequency)
		self.years = plant_years_relative[self.years_idx]
