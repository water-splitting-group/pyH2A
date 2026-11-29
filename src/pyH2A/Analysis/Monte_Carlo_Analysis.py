import os
import concurrent.futures 
import copy
from pathlib import Path
from timeit import default_timer as timer
import numpy as np
from scipy.signal import savgol_filter
from scipy.spatial import distance as scipy_distance
from scipy.stats import norm as normal_distribution
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
from matplotlib.transforms import Bbox

from pyH2A.Utilities.IO import input_resolver_function
from pyH2A.Utilities.IO.input_processing import parse_parameter_to_array

from pyH2A.Utilities.input_modification import (convert_input_to_dictionary,
                                                parse_parameter, 
                                                deep_get,
												get_by_path, 
												set_by_path, 
												read_textfile, 
												file_import, 
												reverse_parameter_to_string,
												Inp_Wrapper)

from pyH2A.Utilities.Analysis_Utilities.analysis_utilities import (select_non_reference_value,
                                                                   read_dependent_variable,
                                                                   process_parameters,
                                                                   substitute_parameters_and_run)


from pyH2A.Utilities.output_utilities import (make_bold, 
                                              format_scientific, 
											  dynamic_value_formatting, 
											  insert_image, 
											  Figure_Lean)

def _mc_response_worker(values: np.ndarray,
                        inp: dict,
						parameters: dict,
						dependent_variable: dict) -> np.ndarray:
	'''Evaluate the model for each set of parameter values (worker function for parallel execution).

	Parameters
	----------
	values : ndarray
		2D array of parameter values, one row per model evaluation (the column
		of each parameter is given by its 'Index').
	inp : dict
		Input dictionary of the model.
	parameters : dict
		Parameters which are varied, as returned by
		:func:`~pyH2A.Utilities.Analysis_Utilities.analysis_utilities.process_parameters`.
	dependent_variable : dict
		Dependent variable, as returned by
		:func:`~pyH2A.Utilities.Analysis_Utilities.analysis_utilities.read_dependent_variable`.

	Returns
	-------
	ndarray
		1D array containing the value of the dependent variable (in its unit) for each
		row of `values`.
	'''

	response_values = []

	# Iterating over each 1D array of parameter values in 2D `values` array
	for value_array in values:
		result = substitute_parameters_and_run(parameters, 
		                                       value_array, 
											   inp, 
											   dependent_variable)
		response_values.append(result)

	return np.asarray(response_values)

def normalize_parameter(parameter, base, limit, log_normalize = False):
	'''Linear or log normalization of parameter (float or array) based on
	base and limit values.

	Parameters
	----------
	parameter : float or ndarray
		Parameter value(s) to be normalized.
	base : float
		Base (reference) value, which is normalized to 0.
	limit : float
		Limit value, which is normalized to 1.
	log_normalize : bool, optional
		If True, logarithmic normalization is used instead of linear normalization.

	Returns
	-------
	float or ndarray
		Normalized parameter value(s).
	'''

	if log_normalize:
		ratio = limit / base
		parameter_ratio = parameter / base
		scaled = np.log10(parameter_ratio) / np.log10(ratio)

	else:
		range_covered = limit - base
		scaled = (parameter - base) / range_covered

	return scaled

def calculate_distance(data, parameters, selection, metric = 'cityblock', log_normalize = False,
					   sum_distance = False):
	'''
	Distance of datapoints to reference is calculated using the specified metric.

	Parameters
	----------
	data : ndarray
		2D array of datapoints containing parameter values for each model.
	parameters : dict
		Dictionary specifying ranges for each parameter.
	selection : list
		List of parameters names used for distance calculation.
	metric : str, optional
		Metric used for distance calculation (e.g. 'cityblock' or
		'euclidean'). Default is 'cityblock'.
	log_normalize : bool, optional
		Flag to control if log normalization is used instead of linear normalization.
	sum_distance : bool, optional
		Flag to control if distance is calculated by simply summing individual 
		normalized values (equal to cityblock distance but without using absolute values,
		hence distance can be negative).

	Returns
	-------
	distances: ndarray
		Array containing distance for each model.

	Notes
	-----
	Parameter ranges and the reference parameters are scaled to be within 
	a n-dimensional unit cube.
	Distances are normalized by the number of dimensions, so that the maximum 
	distance is always 1.
	'''

	number_of_parameters = len(selection)

	reference = []
	data_scaled = np.empty((len(data), number_of_parameters))

	for counter, key in enumerate(selection):
		idx = parameters[key]['Index']
		data_scaled[:,counter] = normalize_parameter(data[:,idx], parameters[key]['Reference'],
													 parameters[key]['Limit'], 
													 log_normalize = log_normalize)
		reference.append(normalize_parameter(parameters[key]['Reference'], parameters[key]['Reference'],
											 parameters[key]['Limit'],
											 log_normalize = log_normalize))
										
	reference_scaled = np.array([reference])

	if sum_distance:
		distances = np.sum(data_scaled, axis = 1)
	else:
		distances = scipy_distance.cdist(data_scaled, reference_scaled, metric = metric)

	if metric == 'cityblock':
		distances = distances / number_of_parameters
	else:
		distances = distances / np.sqrt(number_of_parameters)

	return distances

def extend_limits(limits_original, extension):
	'''Extend limits in both directions by a fraction of their range.

	Parameters
	----------
	limits_original : ndarray
		Lower and upper limit.
	extension : float
		Fraction of the range (upper - lower limit) by which both limits are extended.

	Returns
	-------
	ndarray
		Extended lower and upper limit.
	'''

	limits = np.copy(limits_original)

	limit_range = limits[1] - limits[0]

	limits[0] -= extension * limit_range
	limits[1] += extension * limit_range

	return limits

def coordinate_position(x_reference, x_values, y_reference, y_values):
	'''Determine correct position for base case label in `plot_colored_scatter()`.

	Parameters
	----------
	x_reference : float
		Reference value of the parameter on the x axis.
	x_values : ndarray
		Value range of the parameter on the x axis.
	y_reference : float
		Reference value of the parameter on the y axis.
	y_values : ndarray
		Value range of the parameter on the y axis.

	Returns
	-------
	xtext, ytext : float
		Position of the label in axis fraction coordinates, in the corner of the
		plot in which the base case is located.
	'''

	if x_reference - select_non_reference_value(x_reference, x_values) > 0:
		xtext = 0.81
	else:
		xtext = 0.05

	if y_reference - select_non_reference_value(y_reference, y_values) > 0:
		ytext = 0.93
	else:
		ytext = 0.1

	return xtext, ytext

class Monte_Carlo_Analysis:
	'''Monte Carlo analysis of a pyH2A model (e.g. of its levelized cost or of a life cycle impact).

	Parameters 
	----------
	Dependent variable > [...] > Path to variable : str
		Path to the dependent variable in the model (top key > middle key > bottom key format,
		e.g. Dependent Variables > Levelized cost > Value). The row name is the display name of
		the dependent variable. If several rows are given, the first one is used.
	Dependent variable > [...] > Variable unit : str
		Unit in which the dependent variable is analyzed and reported (e.g. USD/kg[H2]).
	Dependent variable > [...] > Target range : str
		Target range of the dependent variable (in `Variable unit`) specified in the following
		format: lower value; higher value (e.g. "1.5; 1.6").
	Monte_Carlo_Analysis > Samples > Value : int
		Number of samples for Monte Carlo analysis.
	Monte_Carlo_Analysis > Random seed > Value : int, optional
		Seed for the random number generator used to sample the parameter values. With a seed,
		the samples (and hence the results) are reproducible. Without a seed, they differ
		between runs.
	Monte_Carlo_Analysis > Output File > Value : str, optional
		Path to location where output file containing Monte Carlo analysis
		results should be saved.
	Monte_Carlo_Analysis > Input File > Value : str, optional
		Path to location of file containing Monte Carlo analysis results that
		should be read (instead of performing the Monte Carlo analysis).
	Parameters - Monte_Carlo_Analysis > [...] > Parameter path : str
		Path to parameter in input file (top key > middle key > bottom key format, without braces
		and unit, e.g. Photovoltaic > Efficiency > Value). The row name is the display name of
		the parameter, e.g. used for axis labels.
	Parameters - Monte_Carlo_Analysis > [...] > Type : str
		Type of parameter values. If `Type` is 'value', provided values are
		used as is. If `Type` is 'factor', provided values are multiplied 
		with base value of parameter in input file.
	Parameters - Monte_Carlo_Analysis > [...] > Values : str
		Value range for parameter in Monte Carlo analysis. Specified in following
		format: upper limit; lower limit (order is irrelevant). Instead of actual values,
		'Base' or 'Reference' can be used to retrieve base value of parameter in input file
		as one of the values. E.g. 'Base; 20%'. For parameters of type 'factor', the base
		value is a factor of 1 (e.g. '1; 1.5').
	Parameters - Monte_Carlo_Analysis > [...] > File index : int
		Column position of the parameter in the results file read via `Input File`. Parameters
		are matched with the columns of the results file by name. Parameters whose name differs
		from the one in the results file are matched by `File index` instead. This mapping
		allows for changing the display name and position of a parameter in the
		`Parameters - Monte_Carlo_Analysis` analysis table and still ensure correct mapping
		of the read results.

	Attributes
	----------
	dependent_variable : dict
		Dependent variable, see
		:func:`~pyH2A.Utilities.Analysis_Utilities.analysis_utilities.read_dependent_variable`.
	parameters : dict
		Varied parameters, see
		:func:`~pyH2A.Utilities.Analysis_Utilities.analysis_utilities.process_parameters`.
	results : ndarray
		2D array with one row per sample, containing the parameter values (column of each
		parameter given by its 'Index') and the value of the dependent variable (last column).
	target_range : ndarray
		Target range of the dependent variable.
	target_price_data : ndarray
		Rows of `results` within the target range, sorted by the dependent variable.
	distances : ndarray
		Development distances of the samples in `target_price_data`.

	Notes
	-----
	`Parameters - Monte_Carlo_Analysis` contains parameters which are to be varied in
	Monte Carlo Analysis. For each sample, the parameter values are drawn from uniform
	distributions within their value ranges and the model is evaluated (in parallel
	on all available CPUs). Order of parameters can be changed, which for example
	affects the mapping onto different axis in `plot_colored_scatter` (first parameter
	is on x axis, second on y axis, etc.). The name of parameters is displayed during plotting.

	Afterwards, the samples within the target range of the dependent variable are
	selected and their development distances (normalized distances of the parameter
	values from their base values, see
	:func:`~pyH2A.Analysis.Monte_Carlo_Analysis.calculate_distance`) are calculated.
	The results are visualized using the plotting methods, which can be requested in a
	`Methods - Monte_Carlo_Analysis` table.
	'''

	def __init__(self, input_file, run = True):
		self._set_up()
		if run:
			self._run(input_file)

	def _set_up(self):

		self.input_dict = {
			'Dependent variable': {
				'<...>': {
					'Path to variable': {
						'type': {str},
					},
					'Variable unit': {
						'type': {str},
					},
					'Target range': {
						'type': {str}
					},
					'description': 'The dependent variable to be analyzed, e.g. levelized cost or kg[CO2-eq]/kg[H2], '
									'including the unit and label (used for plotting). Also, the target range for the '
									'dependent variable is specified as a string in the format "lower; upper" (e.g. "1.5; 1.54") '
									'in the units of the dependent variable. If several rows are given, the first one is used.'
				}
			},
			'Monte_Carlo_Analysis': {
				'Samples': {
					'Value': {
						'type': {int}
					},
					'description': 'The number of samples to be generated for the Monte Carlo analysis.'
				},
				'Random seed': {
					'Value': {
						'type': {int}
					},
					'optional': True,
					'description': 'Seed for the random number generator used to sample the parameter values. '
									'With a seed, the samples (and hence the results) are reproducible.'
				},
				'Output File': {
					'Value': {
						'type': {str}
					},
					'optional': True,
					'description': 'Path to location where output file containing newly computed Monte Carlo analysis results should be saved.'
				},
				'Input File': {
					'Value': {
						'type': {str}
					},
					'optional': True,
					'description': 'Path to location of input file containing already computed Monte Carlo analysis results. '
									'If specified, these results are read instead of performing the Monte Carlo analysis.'
				}
			},
			'Parameters - Monte_Carlo_Analysis': {
				'<...>': {
					'Parameter path': {
						'type': {str},
					},
					'Type': {
						'type': {str},
					},
					'Values': {
						'type': {str},
					},
					'File index': {
						'type': {int},
					},
					'description': 'The parameters to be varied in the Monte Carlo analysis. '
								   '"Parameter path": The path to the parameter in the input file is specified (without braces and units '
							       'since the parameter is adjusted directly in place). '
								   '"Type": The type of the parameter is specified as either "value" or "factor".'
								   ' If `Type` is "value", provided values are used as is. If `Type` is "factor", '
								   'provided values are multiplied with base value of parameter in input file. '
								   '"Values": value range for parameter in Monte Carlo analysis. Specified in following format: upper limit; lower limit '
								   '(order is irrelevant). Instead of actual values, "Base" or "Reference" can be used to retrieve base value of parameter '
								   'in input file as one of the values. E.g. "Base; 20%". For parameters of type "factor", the base value is a factor of 1 (e.g. "1; 1.5"). '
								   '"File index": If Monte Carlo results are read from a provided input file, parameters whose name differs from the one '
								   'in that file are matched by their `File index`, the column position of each parameter in the read input file. This mapping allows for changing the '
								   'display name and position of a parameter in the `Parameters - Monte_Carlo_Analysis` analysis table and '
								   'still ensure correct mapping of the read results.'

			}
		}
	}

	def _run(self, input_file):
		'''Initialization of Monte Carlo analysis.

		Parameters
		----------
		input_file : str
			Path to input file.

		Notes 
		-----
		`inp` is generated from provided `input_file` and the dependent variable and
		parameters specified in it are processed.
		If 'Input File' is specified in Monte_Carlo_Analysis table of `input_file`,
		the provided file (which has to contain Monte Carlo simulation 
		data formatted as done by `save_results()` method) is read and Monte Carlo simulation
		results are mapped onto the parameters.
		If 'Input File' is not specified, the parameters are used to generate Monte Carlo
		simulation data (using `perform_monte_carlo_multiprocessing()`),
		which are stored in the specified 'Output File' (if specified).
		Subsequently, Monte Carlo datapoints are selected based on the specified target range,
		development distances are calculated and plots can be generated.
		'''

		inp = convert_input_to_dictionary(input_file)
		self.inp_resolved = input_resolver_function(self.input_dict, Inp_Wrapper(inp), 'Monte_Carlo_Analysis')
		self.inp = inp # used for further model evaluations, e.g. by `target_price_2D_region()`

		# Set color and display name for plotting (based on 'Display Parameters' table in input file, if specified)
		self.color = deep_get(inp, 'Display Parameters', 'Color', 'Value', default = 'darkgreen')
		self.display_name = deep_get(inp, 'Display Parameters', 'Name', 'Value', default = 'Model')

		self.dependent_variable = read_dependent_variable(self.inp_resolved['Dependent variable'],
														  keys = ['Path to variable', 'Variable unit', 'Target range'])
		self.target_range = self.dependent_variable['Target range']
		self.parameters = process_parameters(self.inp_resolved['Parameters - Monte_Carlo_Analysis'],
		                                     inp,
											 keys = ['Parameter path', 'Values', 'Type', 'File index'])

		# If 'Input File' is specified in Monte_Carlo_Analysis table of input file, read provided file containing
		# Monte Carlo results
		if 'Input File' in self.inp_resolved['Monte_Carlo_Analysis']:
			self.read_results(self.inp_resolved['Monte_Carlo_Analysis']['Input File']['Value'])

		# If 'Input File' is not specified, perform Monte Carlo simulation and
		# store results in 'Output File' (if specified)
		else:
			self.values = self.generate_random_values()
			self.perform_full_monte_carlo(inp)

			if 'Output File' in self.inp_resolved['Monte_Carlo_Analysis']:
				self.save_results(self.inp_resolved['Monte_Carlo_Analysis']['Output File']['Value'])

		# Check integrity of parameters in Monte Carlo results,
		# select datapoints within target range,
		# determine principal components and calculate development distances
		self.check_parameter_integrity(self.results)
		self.target_price_components()
		self.determine_principal_components()
		self.development_distance()
		self.full_distance_cost_relationship()

	def generate_random_values(self):
		'''Random parameter values (uniform distribution within the value range of each
		parameter) are generated.

		Returns
		-------
		values : ndarray
			2D array of shape (samples, number of parameters), the column of each parameter
			being given by its 'Index'.

		Notes
		-----
		Values are drawn with :func:`numpy.random.default_rng`, seeded with
		'Monte_Carlo_Analysis > Random seed > Value' (if specified, otherwise with fresh entropy).
		For each parameter (in the order of the parameters table), all samples are drawn at once,
		so that a given seed always results in the same parameter values.
		'''

		samples = self.inp_resolved['Monte_Carlo_Analysis']['Samples']['Value']
		seed = deep_get(self.inp_resolved, 'Monte_Carlo_Analysis', 'Random seed', 'Value')
		random_generator = np.random.default_rng(seed)

		number_parameters = len(self.parameters)
		values = np.empty((samples, number_parameters))

		for key in self.parameters:
			values_range = self.parameters[key]['Values']
			idx = self.parameters[key]['Index']

			values[:,idx] = random_generator.uniform(values_range[0],
													 values_range[1],
													 samples)

		return values

	def perform_monte_carlo_multiprocessing(self, inp, values, return_full_array = True):
		'''Monte Carlo analysis is performed with multiprocessing parallelization across
		all available CPUs.

		Parameters
		----------
		inp : dict
			Input dictionary of the model.
		values : ndarray
			2D array containing parameters variations which are to be evaluated.
		return_full_array : bool, optional
			If `return_full_array` is True, the full 2D array containing parameter
			variations and target response values is returned. Otherwise, a 1D array containing only
			target response values is returned.

		Returns
		-------
		ndarray
			If `return_full_array` is True: 2D array of shape (n_samples, n_parameters + 1)
			with sampled parameter values and the response in the final column.
			Otherwise: 1D array of response values only.

		Notes
		-----
		The first sample is evaluated on its own before the workers start, since it
		initialises objects on disk that the parallel runs read. Its result is the
		first entry of the returned results; row order always matches `values`.
		'''

		# First sample runs alone: it initialises the objects on disk read by the workers
		first_result = _mc_response_worker(values[:1], 
		                                   inp, 
										   self.parameters, 
										   self.dependent_variable)

		remaining = values[1:]
		batch_results = []

		if len(remaining) > 0:
			# os.process_cpu_count() is only available for Python >= 3.13
			cpu_count = getattr(os, 'process_cpu_count', os.cpu_count)()
			max_workers = min(cpu_count or 1, len(remaining))

			# ~10 batches per worker, so progress is reported regularly during the run
			value_batches = np.array_split(remaining, min(10 * max_workers, len(remaining)))
			batch_results = [None] * len(value_batches)
			samples_done = len(first_result)

			print(f'Running Monte Carlo simulation ({len(values)} samples across {max_workers} workers)...')

			with concurrent.futures.ProcessPoolExecutor(max_workers = max_workers) as executor:
				future_to_batch_index = {
					executor.submit(_mc_response_worker, 
					                batch, 
                                    inp, 
                                    self.parameters, 
                                    self.dependent_variable): batch_index
					for batch_index, batch in enumerate(value_batches)
				}

				for future in concurrent.futures.as_completed(future_to_batch_index):
					batch_index = future_to_batch_index[future]
					batch_results[batch_index] = future.result()
					samples_done += len(batch_results[batch_index])
					print(f'  {samples_done}/{len(values)} samples done ({samples_done / len(values):.0%})')

		response_values = np.concatenate([first_result, *batch_results])

		if return_full_array is True:
			return np.c_[values, response_values]
		else:
			return response_values

	def perform_full_monte_carlo(self, inp):
		'''Monte Carlo analysis is performed based on random parameter variations 
		in `self.values`.

		Parameters
		----------
		inp : dict
			Input dictionary of the model.

		Returns
		-------
		self.results : ndarray
			2D array containing the parameter values and the value of the dependent variable
			(last column) for each sample.
		'''

		start = timer()

		self.results = self.perform_monte_carlo_multiprocessing(inp, self.values)

		end = timer()
		print('Time Monte Carlo Multi:', end - start)

	def results_header_entries(self, parameter):
		'''Header entries of a parameter in the results file.

		Parameters
		----------
		parameter : dict
			Parameter from `self.parameters`.

		Returns
		-------
		list of str
			Path (top key > middle key > bottom key), type and value range
			(lower value; upper value) of the parameter.
		'''

		return [reverse_parameter_to_string(parameter['Parameter']),
				str(parameter['Type']),
				'; '.join(str(float(value)) for value in parameter['Values'])]

	def save_results(self, file_name):
		'''Results of Monte Carlo simulation are saved in `file_name` and a 
		formatted header is added. Contains name, parameter path, type and values range 
		from `self.parameters`.

		Parameters
		----------
		file_name : str
			Path to the results file.

		Notes
		-----
		`self.results` is saved as tab separated text file (one row per sample, the last column
		containing the dependent variable). The four header lines (starting with "#") contain the
		names of the parameters and the label of the dependent variable ("Name / Unit"), as well as
		path, type and value range of each parameter (see `results_header_entries()`).
		'''

		header_string = ''
		path_string = ''
		type_string = ''
		values_string = ''

		for key in sorted(self.parameters, key = lambda key: self.parameters[key]['Index']):
			path, value_type, values = self.results_header_entries(self.parameters[key])
			header_string += str(key) + '	'
			path_string += path + '	'
			type_string += value_type + '	'
			values_string += values + '	'

		header_string += self.dependent_variable['Label']
		complete_string = header_string + '\n' + path_string + '\n' + type_string + '\n' + values_string

		np.savetxt(Path(file_name), self.results, header = complete_string, delimiter = '	')

	def read_results(self, file_name):
		'''Reads Monte Carlo simulation results from `file_name`.

		Parameters
		----------
		file_name : str
			Path to file containing Monte Carlo simulation results.	

		Returns
		-------
		self.results : ndarray
			Array containing parameter values and value of the dependent variable for each sample.

		Raises
		------
		ValueError
			If the dependent variable or the parameters stored in `file_name` do not match
			those specified in the input file.

		Notes
		-----
		Assumes formatting created by `self.save_results()` function.
		Header must contain name of parameters (and the label of the dependent variable),
		path to parameters in input file, type of parameter and value range.
		Each parameter in `self.parameters` (specified in the input file) is mapped onto the column
		of `file_name` with the same name. If the name of a parameter has been changed in the input
		file and is different from the parameter stored in `file_name`, it is mapped onto the column
		specified by its `File index`. The column is stored as 'Index' of the parameter.
		Path, type and value range of each parameter have to match those stored in `file_name`
		and each parameter stored in `file_name` has to be mapped.
		'''

		self.results = read_textfile(file_name, delimiter = '	', mode = 'r')

		# Header lines: names, paths, types and value ranges of the stored parameters
		header = []

		with file_import(file_name, mode = 'r') as file_read:
			for line in file_read:
				if line[0] != '#':
					break
				header.append(parse_parameter(line.strip(' #\n'), delimiter = '	'))

		names = header[0][:-1] # Last column contains dependent variable
		columns = list(zip(*header[1:]))

		if header[0][-1] != self.dependent_variable['Label']:
			raise ValueError(f'Dependent variable "{header[0][-1]}" in {file_name} differs from the one in the input file ("{self.dependent_variable["Label"]}").')

		for name, parameter in self.parameters.items():
			# Identical name: mapping by name, otherwise mapping by File index
			index = names.index(name) if name in names else parameter['File index']
			stored = list(columns[index]) if 0 <= index < len(names) else None

			if stored != self.results_header_entries(parameter):
				raise ValueError(f'Parameter "{name}" ({self.results_header_entries(parameter)}) does not match column {index} of {file_name} ({stored}).')

			parameter['Index'] = index

		if sorted(parameter['Index'] for parameter in self.parameters.values()) != list(range(len(names))):
			raise ValueError(f'Parameters stored in {file_name} ({names}) differ from those in the input file ({list(self.parameters)}).')

	def check_parameter_integrity(self, values):
		'''Checking that parameters in `self.results` are within 
		ranges specified in `self.parameters['Values']`.

		Parameters
		----------
		values : ndarray
			2D array of parameter values (column of each parameter given by its 'Index').

		Raises
		------
		AssertionError
			If a parameter value is outside of the value range of the parameter, or
			reference or limit value are not part of the value range.
		'''

		for name, parameter in self.parameters.items():
			results = values[:,parameter['Index']]
			
			minimum = np.amin(results)
			maximum = np.amax(results)

			assert minimum >= parameter['Values'][0], 'Minimum value of {0} ({1}) is smaller than specified range ({2}).'.format(name, minimum, parameter['Values'])
			assert maximum <= parameter['Values'][1], 'Maximum value of {0} ({1}) is larger than specified range ({2}).'.format(name, maximum, parameter['Values']) 

			reference = parameter['Reference']
			limit = parameter['Limit']
			values_range = parameter['Values']

			assert reference in values_range, f'Reference value {reference} not found in value range {values_range} for {name}'
			assert limit in values_range, f'Limit value {limit} not found in value range {values_range} for {name}'

	def generate_parameter_string_table(self, base_string = 'Base', limit_string = 'Limit', 
										format_cutoff = 6):
		'''String of parameter table is generated, used in `self.render_parameter_table`.

		Parameters 
		----------
		base_string : str, optional
			String used to label base column.
		limit_string : str, optinal
			String used to label limit column.
		format_cutoff : int
			Length of number string at which it is converted to 
			scientific/millified representation.
		'''

		self.parameter_string = make_bold(self.display_name) + '\n'
		self.parameter_table = {'Table Data': [[make_bold(self.display_name), 
												make_bold(base_string), '', 
												make_bold(limit_string)]], 'Row Labels': []}

		for key, value in self.parameters.items():
			reference_value = dynamic_value_formatting(value['Reference'], cutoff = format_cutoff)
			limit_value = dynamic_value_formatting(select_non_reference_value(value['Reference'], 
																			  value['Values']), 
																		   cutoff = format_cutoff)

			string = key + ': ' + reference_value + r'$\rightarrow$' + limit_value + '\n'
			self.parameter_string += string

			self.parameter_table['Table Data'].append([key, reference_value, 
													   r'$\longrightarrow$', limit_value])
			self.parameter_table['Row Labels'].append(key)


	def render_parameter_table(self, ax, xpos = 1.05, ypos = 0.0, height = 1.0, 
							   colWidths = [0.55, 0.25, 0.07, 0.25],
							   left_pad = 0.01, edge_padding = 0.02, 
							   fontsize = 12, base_string = 'Base',
							   limit_string = 'Limit',
							   format_cutoff = 7):
		'''Rendering table of parameters which are varied during Monte Carlo analysis.

		Parameters
		----------
		ax : matplotlib.axes
			Axes object in which parameter table is displayed.
		xpos : float, optional
			x axis position of left edge of table in axis fraction coordinates.
		ypos : float, optional
			y axis position of lower edge of table in axis fraction coordinates.
		height : float, optional
			Height of table in axis fraction coordinates (e.g. height = 0.5 meaning that
			the table has half the height of the plot).
		colWidths : list, optional
			List of length 4 with widths for each column from left to right in axis
			fraction coordinates.
		left_pad : float, optional
			Padding of the table on the left site.
		edge_padding: float, optional
			Padding of edges that are drawn.
		fontsize : float, optional
			fontsize for table.
		base_string : str, optional
			String used to label base column.
		limit_string : str, optional
			String used to label limit column.

		Notes
		-----
		Table is rendered in provided matplotlib.axes object.
		'''

		self.generate_parameter_string_table(base_string = base_string, limit_string = limit_string,
											 format_cutoff = format_cutoff)

		bbox = [xpos, ypos, sum(colWidths), height]
		number_of_rows = len(self.parameter_table['Table Data'])
		cell_height = bbox[3] / number_of_rows

		table = ax.table(cellText = self.parameter_table['Table Data'],
						 edges = 'open',
						 bbox = bbox,
						 colWidths = colWidths,
						 cellLoc = 'left')

		for key, cell in table.get_celld().items():
			cell.get_text().set_color('black')
			if key[0] == 0 or key[1] >= 1:
				cell.get_text().set_color(self.color)

		table.auto_set_font_size(False)
		table.set_fontsize(fontsize)

		def set_pad_for_column(col, pad):
			cells = table.get_celld()
			column = [cell for cell in table.get_celld() if cell[1] == col]
			for cell in column:
				cells[cell].PAD = pad

		set_pad_for_column(col=0, pad = left_pad)

		def plot_edge(row_position, edge_padding):

			if row_position == 'last':
				y_edge = bbox[1] + edge_padding
			else:
				y_edge = bbox[1] + bbox[3] - (row_position * cell_height) + edge_padding

			table_edge = ax.annotate('', xy = (bbox[0], y_edge), 
									 xytext = (bbox[0] + bbox[2], y_edge), 
									 xycoords = ax.transAxes, textcoords = ax.transAxes, 
									 arrowprops={'arrowstyle': '-', 'color': self.color})

		plot_edge(1, edge_padding)
		plot_edge('last', 0)

	def target_price_components(self):
		'''Monte Carlo simulation results are sorted by the dependent variable and the entries of
		`self.results` with a dependent variable value within the specified target range are stored
		in `self.target_price_data`.

		Returns
		-------
		self.target_price_data : ndarray
			Rows of `self.results` within the target range (bounds included), sorted
			by the dependent variable.

		Raises
		------
		ValueError
			If no sample is within the target range.
		'''

		results_sorted = self.results[np.argsort(self.results[:,-1])]
		within_target_range = ((results_sorted[:,-1] >= np.amin(self.target_range)) &
							   (results_sorted[:,-1] <= np.amax(self.target_range)))
		data = results_sorted[within_target_range]

		if len(data) == 0:
			raise ValueError(f'None of the {len(self.results)} Monte Carlo samples is within the target range '
							 f'{self.target_range} ({self.dependent_variable["Label"]}).')

		self.target_price_data = data

	def determine_principal_components(self):
		'''Converting parameters to list sorted by input index.

		Returns
		-------
		self.principal : list
			Parameter names, in the order of the parameters table (`Input Index`).
		self.base_case : list
			Reference values of the parameters, in the order of the columns of
			`self.results` (`Index`).
		'''

		# placeholder for actual PCA
		# parameter/principal component class instead of dict
		# map PCs to W, X, Y, Z?

		self.principal = [None] * len(self.parameters)
		self.base_case = [None] * len(self.parameters)

		for key, parameter in self.parameters.items():
			self.principal[parameter['Input Index']] = key
			self.base_case[parameter['Index']] = parameter['Reference']

	def target_price_2D_region(self, grid_points = 15):
		'''Determining largest region spanned by first two parameters within which
		target prices can be achieved.

		Parameters
		----------
		grid_points : int, optional
			Number of grid points to determine density of grid evaluation.

		Returns
		-------
		target_price_2D_region : dict
			Dict of ndarrays with information of target price 2D region: the grid values of
			the first two parameters ('Grid Values', output of `numpy.meshgrid`) and the
			corresponding values of the dependent variable ('Dependent Variable 2D').

		Notes
		-----		
		Model is evaluated on grid spanned by first two parameters (density of grid is controlled by 
		grid_points), other parameters are set to limit (non-reference) values.
		Output is a dictionary, which can be used to overlay
		target price region onto scatter ploting using plt.contourf
		'''

		grid_axes = np.empty((2, grid_points))
		grid_idx = []

		values = np.empty((grid_points**2, len(self.parameters)))

		for key, parameter in self.parameters.items():
			if parameter['Input Index'] < 2:
				value_range = parameter['Values']

				grid_axis = np.linspace(value_range[0], value_range[1], grid_points)
				grid_axes[parameter['Input Index']] = grid_axis
				grid_idx.append([parameter['Index'], parameter['Input Index']])

			else:
				used_value = select_non_reference_value(parameter['Reference'], parameter['Values'])
				values[:,parameter['Index']] = np.ones(len(values)) * used_value

				parameter['Target Price Range'] = {}
				parameter['Target Price Range']['Range'] = self.target_range
				parameter['Target Price Range']['Used Value'] = used_value

		grid_values = np.meshgrid(*grid_axes)
		grid_values_ravel = np.c_[[np.ravel(i) for i in grid_values]].T

		for idx, idx_input in grid_idx:
			values[:,idx] = grid_values_ravel[:,idx_input]

		self.check_parameter_integrity(values)	

		response = self.perform_monte_carlo_multiprocessing(self.inp, values, return_full_array = False)
		response_2D = np.reshape(response, (grid_points, grid_points))

		return {'Grid Values': grid_values, 'Dependent Variable 2D': response_2D}

	def development_distance(self, metric = 'cityblock', log_normalize = False, sum_distance = False):
		'''Calculation of development distance for models within target price range.

		Parameters
		----------
		metric: str, optional
			Metric used for distance calculation, defaults to `cityblock`.
		log_normalize : bool, optional
			Flag to control if log normalization is used instead of linear normalization.
		sum_distance : bool, optional
			Flag to control if distance is calculated by simply summing individual
			normalized values (see
			:func:`~pyH2A.Analysis.Monte_Carlo_Analysis.calculate_distance`).

		Returns
		-------
		self.distances: ndarrray
			Array containing distances for models within target price range.
		self.target_distances_sorted : ndarray
			Rows of `self.target_price_data` with their distance appended as last
			column, sorted by distance.
		self.shortest_target_distance : dict
			Parameter values, value of the dependent variable (keyed by its name) and
			distance of the model within the target range with the shortest distance.

		Notes
		-----
		The euclidean or cityblock distance in n-dimensional space of each Monte Carlo simulation datapoint within 
		the target price range to the reference point is calculated and stored in self.distances.
		Parameter ranges and the reference parameters are scaled to be within a n-dimensional unit cube.
		Distances are normalized by the number of dimensions, so that the maximum distance is always 1.'''

		self.distances = calculate_distance(self.target_price_data, self.parameters, 
											self.principal, metric = metric,
											log_normalize = log_normalize,
											sum_distance = sum_distance)

		target_distances = np.c_[self.target_price_data, self.distances]
		self.target_distances_sorted = target_distances[np.argsort(target_distances[:,-1])]

		self.shortest_target_distance = {}

		for key, item in self.parameters.items():
			self.shortest_target_distance[key] = self.target_distances_sorted[0][item['Index']]

		self.shortest_target_distance[self.dependent_variable['Name']] = self.target_distances_sorted[0][-2]
		self.shortest_target_distance['Distance'] = self.target_distances_sorted[0][-1]

	def full_distance_cost_relationship(self, metric = 'cityblock', reduction_factor = 25, 
										poly_order = 4, log_normalize = False, sum_distance = False):
		'''Calculation of development distance for all datapoints from Monte Carlo Analysis and
		calculation of Savitzky-Golay filter.

		Parameters
		----------
		metric : str, optional
			Distance metric used for 
			:func:`~pyH2A.Analysis.Monte_Carlo_Analysis.calculate_distance`
		reduction_factor : int, optional
			Determines window size for Savitzky-Golay filter (number of samples divided
			by `reduction_factor`, at least `poly_order` + 1).
		poly_order : int, optional
			Order of polynomial for Savitzky-Golay filter
		log_normalize : bool, optional
			Flag to control if log normalization is used instead of linear normalization.
		sum_distance : bool, optional
			Flag to control if distance is calculated by simply summing individual
			normalized values (see
			:func:`~pyH2A.Analysis.Monte_Carlo_Analysis.calculate_distance`).

		Returns
		-------
		self.results_distances_sorted : ndarray
			Sorted array of distances for all datapoints from Monte Carlo Analysis.
		self.distances_cost_savgol : ndarray
			Savitzky-Golay filter results.
		'''

		# Window length has to be odd and larger than poly_order
		window_length = max(int(len(self.results)/reduction_factor), poly_order + 1)

		if window_length % 2 == 0:
			window_length += 1

		distances = calculate_distance(self.results, self.parameters, 
									   self.principal, metric = metric,
									   log_normalize = log_normalize,
									   sum_distance = sum_distance)

		results_distances = np.c_[self.results, distances]
		self.results_distances_sorted = results_distances[np.argsort(results_distances[:,-1])]

		smoothed = savgol_filter(self.results_distances_sorted[:,-2], window_length, poly_order)
	
		self.distances_cost_savgol = np.c_[self.results_distances_sorted[:,-1], smoothed]

	def target_range_title(self, title_string):
		'''Title stating the target range of the dependent variable, used in plots.

		Parameters
		----------
		title_string : str
			Beginning of the title, e.g. 'Target range:'.

		Returns
		-------
		str
			`title_string` followed by the target range and the unit of the dependent variable.
		'''

		return f'{title_string.strip()} {self.target_range[0]} - {self.target_range[1]} {self.dependent_variable["Unit"]}'

	def plot_complete_histogram(self, bins = None, xlim_low = None, xlim_high = None,
								xlabel_string = None,
								ylabel_string = 'Normalized Frequency',
								image_kwargs = {}, plot_kwargs = {},
								**kwargs):
		'''Complete histogram of the dependent variable distribution from Monte Carlo analysis

		Parameters 
		----------
		bins : int, optional
			Number of bins for histogram. If `None`, bins is calculated
			from the size of `self.results`.
		xlim_low : float or None, optional
			Lower x axis limit.
		xlim_high : float or None, optional
			Higher x axis limit.
		xlabel_string : str or None, optional
			String for x axis label. If `None`, the label of the dependent variable is used.
		ylabel_string : str, optional
			String for y axis label.
		image_kwargs: dict, optional
			Dictionary containing optional keyword arguments for
			:func:`~pyH2A.Utilities.output_utilities.insert_image`
		plot_kwargs: dict, optional
			Dictionary containing optional keyword arguments for
			:func:`~pyH2A.Utilities.output_utilities.Figure_Lean`, has priority over `**kwargs`.
		**kwargs: 
			Additional `kwargs` passed to 
			:func:`~pyH2A.Utilities.output_utilities.Figure_Lean`

		Returns
		-------
		figure : matplotlib.fig or None
			matplotlib.fig is returned.
		'''

		kwargs = {**{'right': 0.95, 'bottom': 0.15, 'top': 0.95,
	 			     'fig_width': 7, 'fig_height': 4, 'font_size': 12,
	 			     'name': 'Monte_Carlo_Complete_Histogram'}, 
	 			  **kwargs, **plot_kwargs}

		image_kwargs = {**{'path': None, 'x': 0.5, 'y': 0.8, 'zoom': 0.08}, 
						**image_kwargs}

		figure = Figure_Lean(**kwargs)
		ax = figure.ax

		if bins is None:
			bins = int(len(self.results) / 20)

		ax.hist(self.results[:,-1], bins = bins, density=True, color=self.color, edgecolor = 'black')

		if xlabel_string is None:
			xlabel_string = self.dependent_variable['Label']

		ax.set_xlabel(xlabel_string)
		ax.set_ylabel(ylabel_string)

		if xlim_low is not None:
			ax.set_xlim(xlim_low, xlim_high)

		if image_kwargs['path'] is not None:
			insert_image(ax = ax, **image_kwargs)

		figure.execute()

		return figure.fig

	def plot_colored_scatter(self, limit_extension = 0.03,   
							 title_string = 'Target range:',
							 base_string = 'Base',
							 grid_points = 15,
							 image_kwargs = {}, plot_kwargs = {},  
							 **kwargs):
		'''Plotting colored scatter plot showing all models within target price range.

		Parameters
		----------
		limit_extension: float, optional
			Amount of limit extension of axes as fraction of axis range.
		title_string : str, optional
			String for title (followed by the target range).
		base_string : str, optional
			String to label base case datapoint.
		grid_points : int, optional
			Number of grid points per axis used to determine the shaded target region
			(see :func:`~pyH2A.Analysis.Monte_Carlo_Analysis.Monte_Carlo_Analysis.target_price_2D_region`,
			requires `grid_points` squared model evaluations).
		image_kwargs: dict, optional
			Dictionary containing optional keyword arguments for
			:func:`~pyH2A.Utilities.output_utilities.insert_image`
		plot_kwargs: dict, optional
			Dictionary containing optional keyword arguments for
			:func:`~pyH2A.Utilities.output_utilities.Figure_Lean`, has priority over `**kwargs`.
		**kwargs: 
			Additional `kwargs` passed to 
			:func:`~pyH2A.Utilities.output_utilities.Figure_Lean`

		Returns 
		-------
		figure : matplotlib.fig or None
			matplotlib.fig is returned.

		Notes
		-----
		x, y and color axis are determined by 
		:func:`~pyH2A.Analysis.Monte_Carlo_Analysis.Monte_Carlo_Analysis.determine_principal_components`,
		with pc[0] being the x axis, pc[1] the y axis and pc[2] the color axis. Order can
		be changed by changing order of parameters in input file.
		'''

		kwargs = {**{'left': 0.15, 'right': 0.9, 'bottom': 0.11, 'top': 0.88,
	 			     'fig_width': 6.4, 'fig_height': 4.8, 'font_size': 12,
	 			     'name': 'Monte_Carlo_Colored_Scatter'}, 
	 			  **kwargs, **plot_kwargs}

		image_kwargs = {**{'path': None, 'x': 0.5, 'y': 0.8, 'zoom': 0.08}, 
						**image_kwargs}

		pc = self.principal
		par = self.parameters

		figure = Figure_Lean(**kwargs)
		ax = figure.ax
		fig = figure.fig

		cm = plt.get_cmap('plasma')

		target_region = self.target_price_2D_region(grid_points = grid_points)

		contour_fill = ax.contourf(*target_region['Grid Values'],
							        target_region['Dependent Variable 2D'],
							        levels = [0., max(self.target_range)], 
							        		  alpha = 0.1, colors = [cm(0.0)])

		base_case_h2_cost_appended = np.r_[self.base_case, 0]
		target_price_data_appended = np.vstack((self.target_price_data, 
												base_case_h2_cost_appended))

		scatter = ax.scatter(target_price_data_appended[:,par[pc[0]]['Index']], 
							 target_price_data_appended[:,par[pc[1]]['Index']], 
						 c = target_price_data_appended[:,par[pc[2]]['Index']], 
						 	 cmap = 'plasma', alpha = 1.)

		colorbar = fig.colorbar(scatter, ax=ax)

		ax.set_xlim(extend_limits(par[pc[0]]['Values'], limit_extension))
		ax.set_ylim(extend_limits(par[pc[1]]['Values'], limit_extension))
		scatter.set_clim(par[pc[2]]['Values'])

		ax.set_xlabel(pc[0])
		ax.set_ylabel(pc[1])
		colorbar.set_label(pc[2])

		xtext, ytext = coordinate_position(par[pc[0]]['Reference'], par[pc[0]]['Values'],
										   par[pc[1]]['Reference'], par[pc[1]]['Values']) 

		ax.annotate(make_bold(base_string), xy = (par[pc[0]]['Reference'], 
					par[pc[1]]['Reference']), xytext = (xtext, ytext), 
					textcoords = 'axes fraction')

		ax.set_title(self.target_range_title(title_string))

		ax.grid(color = 'grey', linestyle = '--', linewidth = 0.2, zorder = 0)

		#ax.set_aspect('equal')

		if image_kwargs['path'] is not None:
			insert_image(ax = ax, **image_kwargs)

		figure.execute()

		return figure.fig

	def plot_colored_scatter_3D(self, limit_extension = 0.03,   
							 	title_string = 'Target range:',
							 	plot_kwargs = {}, **kwargs):
		'''3D colored scatter plot of models within target price range.
	
		Parameters
		----------
		limit_extension: float, optional
			Amount of limit extension of axes as fraction of axis range.
		title_string: str, optional
			Title string (followed by the target range).
		plot_kwargs: dict, optional
			Dictionary containing optional keyword arguments for
			:func:`~pyH2A.Utilities.output_utilities.Figure_Lean`, has priority over `**kwargs`.
		**kwargs:
			Additional `kwargs` passed to
			:func:`~pyH2A.Utilities.output_utilities.Figure_Lean`

		Returns
		-------
		fig: matplotlib.figure
			Figure object.

		Notes
		-----
		The first, second and fourth parameter (order determined by
		:func:`~pyH2A.Analysis.Monte_Carlo_Analysis.Monte_Carlo_Analysis.determine_principal_components`)
		are shown on the x, y and z axis, the third parameter determines the color.
		At least four parameters are required.
		'''

		kwargs = {**{'fig_width': 8, 'fig_height': 6, 'font_size': 12,
					 'name': 'Monte_Carlo_Colored_Scatter_3D'},
				  **kwargs, **plot_kwargs}
	
		pc = self.principal
		par = self.parameters

		fig = plt.figure(figsize = (kwargs['fig_width'], kwargs['fig_height']))
		ax = fig.add_subplot(projection = '3d')
		figure = Figure_Lean(provided_figure_and_axis = (fig, ax), **kwargs)

		scatter = ax.scatter(self.target_price_data[:,par[pc[0]]['Index']], 
							 self.target_price_data[:,par[pc[1]]['Index']],  
							 self.target_price_data[:,par[pc[3]]['Index']], 
							 c = self.target_price_data[:,par[pc[2]]['Index']], 
							 cmap = 'plasma', depthshade = False)
	
		colorbar = fig.colorbar(scatter, ax=ax, shrink = 0.9, pad = 0.15)

		ax.set_xlim(extend_limits(par[pc[0]]['Values'], limit_extension))
		ax.set_ylim(extend_limits(par[pc[1]]['Values'], limit_extension))
		ax.set_zlim(extend_limits(par[pc[3]]['Values'], limit_extension))
		scatter.set_clim(par[pc[2]]['Values'])

		ax.set_xlabel(pc[0])
		ax.set_ylabel(pc[1])
		ax.set_zlabel(pc[3])
		colorbar.set_label(pc[2])

		ax.set_title(self.target_range_title(make_bold(title_string)))
	
		ax.grid(color = 'grey', linestyle = '--', linewidth = 0.2, zorder = 0)

		figure.execute()

		return fig

	def plot_distance_histogram(self, ax = None, bins = 25, 
								figure_lean = True, xlabel = False, title = True,
								xlabel_string = 'Development distance',
								ylabel_string = 'Frequency',
								title_string = 'Target range:',
								show_parameter_table = True,
								show_mu = True, mu_x = 0.2, mu_y = 0.5,
								table_kwargs = {}, image_kwargs = {}, plot_kwargs = {},
								 **kwargs):

		'''Plotting development distances as histogram.

		Parameters
		----------
		ax : matplotlib.axes, optional
			Axes object in which plot is drawn. Default is None, creating new plot.
		bins : int, optional
			Number of bins for histogram.
		figure_lean : bool, optional
			If figure_lean is True, matplotlib.fig object is returned.
		xlabel : bool, optional
			Flag to control if x axis label is displayed or not.
		title : bool, optional
			Flag to control if title is displayed or not.
		title_string : str, optional
			String for title (followed by the target range).
		xlabel_string : str, optional
			String for x axis label.
		ylabel_string : str, optional
			String for y axis label.
		show_parameter_table : bool, optional
			Flag to control if parameter table is shown.
		show_mu : bool, optional
			Flag to control if mu and sigma values of normal distribution are shown.
		mu_x : float, optional
			x axis coordinate of shown mu and sigma values in axis coordinates.
		mu_y : float, optional
			y axis coordinate of shown mu and sigma values in axis coordinates.
		table_kwargs : dict, optional
			Dictionary containing optional keyword arguments for 
			:func:`~pyH2A.Analysis.Monte_Carlo_Analysis.Monte_Carlo_Analysis.render_parameter_table`
		image_kwargs: dict, optional
			Dictionary containing optional keyword arguments for
			:func:`~pyH2A.Utilities.output_utilities.insert_image`
		plot_kwargs: dict, optional
			Dictionary containing optional keyword arguments for
			:func:`~pyH2A.Utilities.output_utilities.Figure_Lean`, has priority over `**kwargs`.
		**kwargs: 
			Additional `kwargs` passed to 
			:func:`~pyH2A.Utilities.output_utilities.Figure_Lean`

		Returns 
		-------
		figure : matplotlib.fig or None
			matplotlib.fig is returned if `figure_lean` is True.

		'''

		kwargs = {**{'left': 0.2, 'right': 0.55, 'bottom': 0.25, 'top': 0.85, 'hspace': 0.2,
	 			     'fig_width': 11, 'fig_height': 2.5, 'font_size': 12,
	 			     'name': 'Monte_Carlo_Distance_Histogram'}, 
	 			  **kwargs, **plot_kwargs}

		table_kwargs = {**{'colWidths': [0.55, 0.25, 0.07, 0.25], 'format_cutoff': 7}, 
						**table_kwargs}

		image_kwargs = {**{'path': None, 'x': -0.35, 'y': 0.5, 'zoom': 0.08}, 
						**image_kwargs}

		if ax is None:
			figure = Figure_Lean(**kwargs)
			ax = figure.ax

		if title is True:
			ax.title.set_text(self.target_range_title(title_string))

		yhist, xhist, rectangle = ax.hist(self.distances, bins = bins, density=False, 
										  color=self.color, edgecolor = 'black')
		density = np.sum(np.diff(xhist) * yhist)
	
		mu, std = normal_distribution.fit(self.distances)

		ax.set_xlim(0, 1)
		xmin, xmax = ax.get_xlim()
		x = np.linspace(xmin, xmax, 500)
		p = normal_distribution.pdf(x, mu, std)
		ax.plot(x, p * density, 'k', linewidth=2)

		if xlabel:
			ax.set_xlabel(xlabel_string)
		ax.set_ylabel(ylabel_string)

		if show_mu:
			ax.annotate(f'$\\mu$ = {mu:.2f}\n$\\sigma$ = {std:.3f}', xy = (mu_x, mu_y),
						va = 'center', ha = 'center', xycoords = ax.transAxes)

		if image_kwargs['path'] is not None:
			insert_image(ax = ax, **image_kwargs)

		if show_parameter_table:
			self.render_parameter_table(ax, **table_kwargs)
	
		if figure_lean is True:
			figure.execute()
			return figure.fig
								
	def plot_distance_cost_relationship(self, ax = None, ylim = None, xlim = None, 
										figure_lean = True, 
										parameter_table = True, 
	 									legend_loc = 'upper left',
	 									log_scale = False, 
	 									xlabel_string = 'Development distance',
	 									ylabel_string = None,
	 									linewidth = 1.5,
	 									markersize = 0.2, marker_alpha = 0.2,
	 									table_kwargs = {}, image_kwargs = {}, plot_kwargs = {},
	 									**kwargs):
		'''Plotting relationship of development distance and dependent variable.

		Parameters
		----------
		ax : matplotlib.axes, optional
			Axes object in which plot is drawn. Default is None, creating new plot.
		ylim : array, optional
			Ordered limit values for y axis. Default is None.
		xlim : array, optional
			Ordered limit values for x axis. Default is None.
		figure_lean : bool, optional
			If figure_lean is True, matplotlib.fig object is returned.
		parameter_table : bool, optional
			If parameter_table is True, the parameter table is shown in the plot.
		legend_loc : str, optional
			Controls location of legend in plot. Defaults to 'upper left'.
		log_scale : bool, optional
			If log_scale is True, the y axis will use a log scale.
		xlabel_string : str, optional
			String for x axis label.
		ylabel_string : str or None, optional
			String for y axis label. If `None`, the label of the dependent variable is used.
		linewidth : float, optional
			Line width for smoothed trendline.
		markersize : float, optional
			Size of markers in scatter plot.
		marker_alpha : float, optional
			Transparency of markers in scatter plot (0: maximum transpareny, 1: no transparency).
		table_kwargs : dict, optional
			Dictionary containing optional keyword arguments for 
			:func:`~pyH2A.Analysis.Monte_Carlo_Analysis.Monte_Carlo_Analysis.render_parameter_table`
		image_kwargs: dict, optional
			Dictionary containing optional keyword arguments for
			:func:`~pyH2A.Utilities.output_utilities.insert_image`
		plot_kwargs: dict, optional
			Dictionary containing optional keyword arguments for
			:func:`~pyH2A.Utilities.output_utilities.Figure_Lean`, has priority over `**kwargs`.
		**kwargs: 
			Additional `kwargs` passed to 
			:func:`~pyH2A.Utilities.output_utilities.Figure_Lean`

		Returns 
		-------
		figure : matplotlib.fig or None
			matplotlib.fig is returned if `figure_lean` is True.
		'''

		kwargs = {**{'left': 0.1, 'right': 0.9, 'bottom': 0.15, 'top': 0.95,
	 			     'fig_width': 7, 'fig_height': 4, 'font_size': 12,
	 			     'name': 'Monte_Carlo_Distance_Cost_Relationship'}, 
	 			  **kwargs, **plot_kwargs}

		table_kwargs = {**{'xpos': 1.4, 'height': 0.23, 'edge_padding': 0.0}, 
						**table_kwargs}

		image_kwargs = {**{'path': None, 'x': 0.5, 'y': 0.8, 'zoom': 0.08}, 
						**image_kwargs}

		if ax is None:
			figure = Figure_Lean(**kwargs)
			ax = figure.ax

		ax.plot(self.results_distances_sorted[:,-1], self.results_distances_sorted[:,-2], '.', 
				markersize = markersize, color = self.color, alpha = marker_alpha)
		ax.plot(self.distances_cost_savgol[:,0], self.distances_cost_savgol[:,1], color = self.color, 
			    label = self.display_name, linewidth = linewidth)

		ax.axhspan(self.target_range[0], self.target_range[1], color = 'grey', alpha = 0.7)

		if log_scale:
			ax.set_yscale('log')
			fmt = mticker.StrMethodFormatter("{x:g}")
			ax.yaxis.set_major_formatter(fmt)
		#else:
		if ylim is not None:
			ax.set_ylim(ylim[0], ylim[1])
		
		if xlim is not None:
			ax.set_xlim(xlim[0], xlim[1])

		if ylabel_string is None:
			ylabel_string = self.dependent_variable['Label']

		ax.set_xlabel(xlabel_string)
		ax.set_ylabel(ylabel_string)
		ax.grid(color = 'grey', linestyle = '--', linewidth = 0.2, zorder = 0)
		ax.legend(loc = legend_loc)

		if parameter_table is True:
			self.render_parameter_table(ax, **table_kwargs)

		if image_kwargs['path'] is not None:
			insert_image(ax = ax, **image_kwargs)

		if figure_lean is True:
			figure.execute()
			return figure.fig

	def plot_target_parameters_by_distance(self, ax = None, figure_lean = True,
										   xlabel_string = 'Development distance',
										   ylabel_string = 'Normalized value (0: base, 1: limit)',
										   markersize = 8, format_cutoff = 7,
										   image_kwargs = {}, plot_kwargs = {},
										   **kwargs):
		'''Plotting the parameter values of the models within the target range against their
		development distance.

		Parameters
		----------
		ax : matplotlib.axes, optional
			Axes object in which plot is drawn. Default is None, creating new plot.
		figure_lean : bool, optional
			If figure_lean is True, matplotlib.fig object is returned.
		xlabel_string : str, optional
			String for x axis label.
		ylabel_string : str, optional
			String for y axis label.
		markersize : float, optional
			Size of markers.
		format_cutoff : int, optional
			Length of number string at which base and limit values in the legend are
			converted to scientific/millified representation.
		image_kwargs: dict, optional
			Dictionary containing optional keyword arguments for
			:func:`~pyH2A.Utilities.output_utilities.insert_image`
		plot_kwargs: dict, optional
			Dictionary containing optional keyword arguments for
			:func:`~pyH2A.Utilities.output_utilities.Figure_Lean`, has priority over `**kwargs`.
		**kwargs: 
			Additional `kwargs` passed to 
			:func:`~pyH2A.Utilities.output_utilities.Figure_Lean`

		Returns 
		-------
		figure : matplotlib.fig or None
			matplotlib.fig is returned if `figure_lean` is True.

		Notes
		-----
		Parameter values are normalized (0: base value, 1: limit value, see
		:func:`~pyH2A.Analysis.Monte_Carlo_Analysis.normalize_parameter`) so that all
		parameters can be shown on the same axis. The plot shows which parameter values
		allow for reaching the target range at a given development distance. The legend
		(next to the plot) lists base and limit value of each parameter.
		'''

		kwargs = {**{'left': 0.07, 'right': 0.5, 'bottom': 0.15, 'top': 0.95,
	 			     'fig_width': 13, 'fig_height': 4, 'font_size': 12,
	 			     'name': 'Monte_Carlo_Target_Parameters_By_Distance'}, 
	 			  **kwargs, **plot_kwargs}

		image_kwargs = {**{'path': None, 'x': 0.5, 'y': 0.8, 'zoom': 0.08}, 
						**image_kwargs}

		if ax is None:
			figure = Figure_Lean(**kwargs)
			ax = figure.ax

		distances = self.target_distances_sorted[:,-1]

		for name in self.principal:
			parameter = self.parameters[name]
			normalized_values = normalize_parameter(self.target_distances_sorted[:,parameter['Index']],
													parameter['Reference'], parameter['Limit'])
			label = (f"{name}: {dynamic_value_formatting(parameter['Reference'], cutoff = format_cutoff)}"
					 f" $\\rightarrow$ {dynamic_value_formatting(parameter['Limit'], cutoff = format_cutoff)}")

			ax.plot(distances, normalized_values, '.', markersize = markersize, label = label)

		ax.set_xlabel(xlabel_string)
		ax.set_ylabel(ylabel_string)
		ax.grid(color = 'grey', linestyle = '--', linewidth = 0.2, zorder = 0)
		ax.legend(loc = 'center left', bbox_to_anchor = (1.02, 0.5),
				  title = r'Parameter: base $\rightarrow$ limit')

		if image_kwargs['path'] is not None:
			insert_image(ax = ax, **image_kwargs)

		if figure_lean is True:
			figure.execute()
			return figure.fig








