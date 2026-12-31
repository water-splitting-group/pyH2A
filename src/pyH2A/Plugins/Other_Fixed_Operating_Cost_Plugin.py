from pyH2A.Utilities.IO import input_resolver_function, output_inserter_function
from pyH2A.Utilities.Unit_Handler.quantity import Quantity
import numpy as np

class Other_Fixed_Operating_Cost_Plugin:
	'''Calculation of yearly fixed operating costs.

	Parameters
	----------
	Time > Years > Value : dict
		Dictionary containing all time-related quantities.
	Inflation > Combined inflator > Value: float
		Product of CEPCI and CI inflation factors, applied to all other fixed operating costs.
	Inflation > Inflation correction > Value : float
		Inflation correction accounting for startup year offset.
	Inflation > Inflation factor full > Value : ndarray
		Inflation factor of each year.
	Financial Input Values > Start-up time > Value : int or float
		Start-up time in years.
	Financial Input Values > Fraction of fixed operating costs during start-up > Value : float
		Fraction of fixed operating costs incurred during start-up.
	Fixed Operating Costs > Labor Cost - inflated > Value : float, int
		Yearly total labor cost after applying labor inflator.
	<...> Other Fixed Operating Cost <...> >> Value : float
		Yearly other fixed operating costs, ``sum_all_tables()`` is used.

	Returns
	-------
	<...> Other Fixed Operating Cost <...> > Summed total > Value : float
		Summed total for each individual table in "Other Fixed Operating Cost" group.
	Other Fixed Operating Cost > Summed group total > Value : float
		Summed total for all the tables in "Other Fixed Operating Cost" group.
	Other Fixed Operating Cost > Contributions > Value : dict
		Contribution of each table to the total other fixed operating costs,
		summed over the plant lifetime as they enter the cash flow.
	Fixed Operating Costs > Total > Value : float
		Sum of total yearly labor costs and yearly other fixed operating costs.
	Fixed Operating Costs > Annual > Value : ndarray
		Total fixed operating cost for each year of the analysis, corrected for inflation,
		reduced by the applicable fraction during the start-up years, and set to zero before
		the start of operation (i.e. during construction). Used by the discounted cash flow
		analysis.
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
				"Combined inflator": {
					"Value": {
						"type": {int, float,},
						"bounds": (0, None),
					},
					"Unit": {
						"dimension": "dimensionless",
					},
		   			"optional": False,
					"description": "Combined inflation factor"
				},
				"Inflation correction": {
					"Value": {
						"type": {int, float,},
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
			},
			"Financial Input Values": {
				"Start-up time": {
					"Value": {
						"type": {int, float},
						"bounds": (0, None),
					},
					"Unit": {
						"dimension": "time",
					},
					"optional": False,
					"description": "Start-up time in years."
				},
				"Fraction of fixed operating costs during start-up": {
					"Value": {
						"type": {int, float},
						"bounds": (0, None),
					},
					"Unit": {
						"dimension": "dimensionless",
					},
					"optional": False,
					"description": "Fraction of fixed operating costs incurred during start-up."
				},
			},
			"Fixed Operating Costs": {
				"Labor cost - inflated": {
					"Value": {
						"type": {int, float,},
						"bounds": (0, None),
					},
					"Unit": {
						"dimension": "currency",
					},
					"description": "Yearly total labor cost after applying labor inflator."
				},
			},
			"<...> Other Fixed Operating Cost <...>": {
				"<...>": {
					"Value": {
						"type": {int, float,},	
						"bounds": (0, None),
					},
					"Unit": {
						"dimension": "currency",
					},
					"optional": True,
					"description": "Other yearly fixed operating costs."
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
			},
		}

		self.output_dict = {
			"Fixed Operating Costs": {
				"Total": {
					"Value": {
						"inserted_value": "total_fixed_operating_cost",
						"type": {int, float,},
						"dimension": "currency",	
					},
					"optional": False,
					"description": "Total yearly fixed operating cost, sum of total labor cost and total other fixed operating cost, with inflators applied."
				},
				"Annual": {
					"Value": {
						"inserted_value": "annual_fixed_operating_cost",
						"type": {np.ndarray,},
						"dimension": "currency",
					},
					"optional": False,
					"description": "Total fixed operating cost for each year of the analysis, corrected for "
								   "inflation, reduced by the applicable fraction during the start-up years, "
								   "and set to zero before the start of operation (i.e. during construction). "
								   "Used by the discounted cash flow analysis."
				},
			},
			"Other Fixed Operating Cost": {
				"Contributions": {
					"Value": {
						"inserted_value": "contributions",
						"type": {dict,},
						"dimension": "currency",
					},
					"optional": False,
					"description": "Contribution of each table to the total other fixed operating costs, summed over the plant lifetime as they enter the cash flow (including inflation and the start-up fraction)."
				},
			},
			"special_insertions":
				{"sum_all_tables": {
					"<...> Other Fixed Operating Cost <...>": {
						"Summed total": {
							"Value": {
								"type": {int, float},
								"dimension": "currency"
							},
							"description": "Summed total of other fixed operating costs for each table."
						},
					},
					"Other Fixed Operating Cost": {
						"Summed total": {
							"Value": {
								"type": {int, float},
								"dimension": "currency"
							},
							"description": "Summed total of other fixed operating costs for this table."
						},
						"Summed group total": {
							"Value": {
								"type": {int, float},
								"dimension": "currency"
							},
							"description": "Summed total of other fixed operating costs for all the tables"
						},
					},			
				},
			},
		}

	def _run(self, dcf):
		self.input_dict_resolved = input_resolver_function(self.input_dict, dcf, 'Other_Fixed_Operating_Cost_Plugin')

		self.total_fixed_operating_cost = self.calculate_total_fixed_operating_cost()
		self.annual_fixed_operating_cost = self.calculate_annual_fixed_operating_cost()
		self.calculate_contributions()

		output_inserter_function(self.output_dict, self, dcf, 'Other_Fixed_Operating_Cost_Plugin')

	def calculate_total_fixed_operating_cost(self):
		'''Calculation of total fixed operating cost by summing total labor cost and total other fixed operating cost.'''

		labor = self.input_dict_resolved['Fixed Operating Costs']['Labor cost - inflated']['Value']
		other = self.input_dict_resolved['Other Fixed Operating Cost']['Summed group total']['Value']

		self.other_inflated = Quantity(other.unit['USD']
									   * self.input_dict_resolved['Inflation']['Combined inflator']['Value'].unit['-'],
							  'USD')

		total = Quantity(labor.unit['USD'] + self.other_inflated.unit['USD'], 'USD')

		return total

	def calculate_contributions(self) -> None:
		'''Calculate the contribution of each `Other Fixed Operating Cost` table to the cash flow,
		summed over all years.
		'''

		other = self.input_dict_resolved['Other Fixed Operating Cost']['Contributions']['Value']
		combined_inflator = self.input_dict_resolved['Inflation']['Combined inflator']['Value'].unit['-']
		lifetime_multiplier = np.sum(self.yearly_multiplier)

		data = {}
		for table, yearly_cost in other['Data'].items():
			yearly_cost_inflated = yearly_cost.unit['USD'] * combined_inflator
			data[table] = Quantity(yearly_cost_inflated * lifetime_multiplier, 'USD')

		self.contributions = {
			'Data': data,
			'Total': Quantity(self.other_inflated.unit['USD'] * lifetime_multiplier, 'USD'),
			'Table Group': 'Other Fixed Operating Cost',
		}

	def calculate_annual_fixed_operating_cost(self):
		'''Calculation of total fixed operating cost for each year of the analysis, required by the
		discounted cash flow analysis. The (constant, per-operating-year) total fixed operating cost
		is multiplied by `yearly_multiplier`, which covers the full analysis period. It corrects for
		inflation, applies the fraction during the start-up years and is zero before the start of
		operation.
		'''

		time_dict = self.input_dict_resolved['Time']['Years']['Value']
		start_idx = int(round(time_dict['Start index'].unit['-']))

		inflation_correction = self.input_dict_resolved['Inflation']['Inflation correction']['Value']
		inflation_factor_full = self.input_dict_resolved['Inflation']['Inflation factor full']['Value']
		start_up_time = self.input_dict_resolved['Financial Input Values']['Start-up time']['Value']
		fraction_during_start_up = self.input_dict_resolved['Financial Input Values']['Fraction of fixed operating costs during start-up']['Value']

		self.yearly_multiplier = inflation_correction.unit['-'] * inflation_factor_full.unit['-']

		start_up_time_idx = start_idx + int(round(start_up_time.unit['year']))

		self.yearly_multiplier[:start_up_time_idx] *= fraction_during_start_up.unit['-']
		self.yearly_multiplier[:start_idx] = 0

		return Quantity(self.total_fixed_operating_cost.unit['USD'] * self.yearly_multiplier, 'USD')
