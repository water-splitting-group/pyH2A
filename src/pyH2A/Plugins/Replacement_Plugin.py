from pyH2A.Plugins.Discounted_Cash_Flow_Plugin import MACRS_depreciation
from pyH2A.Utilities.IO import input_resolver_function, output_inserter_function
from pyH2A.Utilities.Unit_Handler.quantity import Quantity
import numpy as np

# Longest replacement interval (in years) for which a replacement is a
# consumable, which is an operating cost instead of an investment.
LONGEST_CONSUMABLE_LIFETIME = 1

# Longest depreciation schedule (in years) for replacements, based on the
# H2A rules: https://www.hydrogen.energy.gov/program-areas/systems-analysis/h2a-analysis/h2a-production/h2a-prod-rules
LONGEST_REPLACEMENT_DEPRECIATION = 7


def calculate_yearly_refills(lifetime: float,
                             operation_years_relative: np.ndarray) -> np.ndarray:
	'''Calculate how many refills of a consumable are used in each year.

	The consumable is used up continuously, like a utility. The first fill
	is not included, because it is part of the initial capital cost.

	Parameters
	----------
	lifetime : float
		Lifetime of one fill in years.
	operation_years_relative : np.ndarray
		Years of operation, starting at 0.

	Returns
	-------
	yearly_refills : np.ndarray
		Number of refills used in each year of operation.

	Examples
	--------
	>>> calculate_yearly_refills(0.5, np.arange(3))
	array([1., 2., 2.])
	>>> calculate_yearly_refills(1.5, np.arange(3))
	array([0.        , 0.33333333, 0.66666667])
	'''

	time_after_first_fill = operation_years_relative + 1 - lifetime
	fraction_of_year = np.clip(time_after_first_fill, 0, 1)

	return fraction_of_year / lifetime


class Replacement_Plugin:
	'''Calculating yearly overall replacement costs based on one-time replacement costs and frequency.
	Entries in `Planned Replacement` which are replaced at least once per year are consumables. Their
	cost is a variable operating cost. All other replacements are investments, which are depreciated
	over their replacement interval, but not longer than 7 years.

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
		unplanned replacement costs) without consumables, set to zero for the years before the
		start of operation (i.e. during construction).
	Replacement > Depreciation charge > Value : ndarray
		Depreciation charge of the replacement costs for each year.
	Replacement > Contributions > Value : dict
		Contribution of each `Planned Replacement` entry and of unplanned replacement to the
		total replacement costs, summed over the plant lifetime as they enter the cash flow.
	Other Variable Operating Cost - Consumables > Refills (yearly cost) > Value : ndarray
		Yearly cost of consumables, only if there are any.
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
								   "but not consumables, and corrected for inflation. Set to zero for the years before "
								   "the start of operation (i.e. during construction)."
				},
				"Depreciation charge": {
					"Value": {
						"inserted_value": "depreciation_charge",
						"type": {np.ndarray,},
						"dimension": "currency",
					},
					"optional": False,
					"description": "Depreciation charge of the replacement costs for each year."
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
			"Other Variable Operating Cost - Consumables": {
				"Refills (yearly cost)": {
					"Value": {
						"inserted_value": "consumables_cost",
						"type": {np.ndarray,},
						"dimension": "currency",
					},
					"optional": True,
					"description": "Yearly cost of the entries in `Planned Replacement` which are replaced at least once per year."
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
		self.calculate_consumables(dcf)
		self.calculate_depreciation_charge()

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
		`Planned Replacement`. Consumables are collected separately.

		Raises
		------
		ValueError
			If a replacement frequency is zero.
		'''

		self.consumables = []
		self.depreciation_schedules = []

		for key, replacement in self.input_dict_resolved['Planned Replacement'].items():
			lifetime = replacement['Frequency_Value'].unit['year']

			# The bounds of the input include zero, which would give an infinite cost.
			if lifetime == 0:
				raise ValueError(f"'Planned Replacement > {key} > Frequency_Value' must not be zero.")

			if lifetime <= LONGEST_CONSUMABLE_LIFETIME:
				self.consumables.append(replacement)
				continue

			planned_replacement = Planned_Replacement(replacement, 
													  self.input_dict_resolved['Time']['Years']['Value']['Plant years relative'].unit['-'], 
													  self.input_dict_resolved['Inflation']['Combined inflator']['Value'].unit['-'])
			
			cost = planned_replacement.cost.unit['USD']
			years_idx = planned_replacement.years_idx

			self.yearly[years_idx] += cost
			self.depreciation_schedules.append((min(lifetime, LONGEST_REPLACEMENT_DEPRECIATION),
												years_idx,
												cost))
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

	def calculate_consumables(self, dcf) -> None:
		'''Calculate the yearly cost of consumables, which `Variable_Operating_Cost_Plugin` corrects
		for inflation. If there are none, no variable operating cost is inserted.

		Parameters
		----------
		dcf : Discounted_Cash_Flow
			Model, to check which plugins have already run.

		Raises
		------
		ValueError
			If the variable operating costs have already been calculated.
		'''

		if not self.consumables:
			return

		# The cost of consumables would be missing from the levelized cost.
		if 'Annual' in dcf.inp.get('Variable Operating Costs', {}):
			raise ValueError("'Workflow > Replacement_Plugin > Position' has to be lower than the position of "
							 "'Variable_Operating_Cost_Plugin', because consumables are variable operating costs.")

		operation_years_relative = self.input_dict_resolved['Time']['Years']['Value']['Operation years relative'].unit['-']
		yearly_cost = np.zeros(len(operation_years_relative))

		for consumable in self.consumables:
			yearly_refills = calculate_yearly_refills(consumable['Frequency_Value'].unit['year'],
													  operation_years_relative)
			yearly_cost += yearly_refills * consumable['Cost_Value'].unit['USD']

		self.consumables_cost = Quantity(yearly_cost, 'USD')

	def calculate_depreciation_charge(self) -> None:
		'''Calculate the depreciation charge of planned and unplanned replacements for each year.
		'''

		plant_years_relative = self.input_dict_resolved['Time']['Years']['Value']['Plant years relative'].unit['-']
		unplanned_schedule = (LONGEST_REPLACEMENT_DEPRECIATION,
							  slice(None),
							  self.unplanned.unit['USD'])
		depreciation_charge = np.zeros(len(plant_years_relative))

		for depreciation_length, years, cost in [*self.depreciation_schedules, unplanned_schedule]:
			yearly_cost = np.zeros(len(plant_years_relative))
			yearly_cost[years] = cost
			depreciation_charge += MACRS_depreciation(plant_years_relative,
													  depreciation_length,
													  yearly_cost * self.yearly_multiplier)

		self.depreciation_charge = Quantity(depreciation_charge, 'USD')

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
