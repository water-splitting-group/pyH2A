import logging
import os
import concurrent.futures 
from datetime import datetime
from timeit import default_timer as timer
import numpy as np
from scipy.signal import savgol_filter
from scipy.spatial import distance as scipy_distance
from scipy.stats import norm as normal_distribution
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker

from pyH2A import __version__
from pyH2A.Analysis.Optimization_Analysis import Optimization_Analysis
from pyH2A.Config.constants import MAXIMUM_RANDOM_SEED
from pyH2A.Utilities.IO import input_resolver_function

from pyH2A.Utilities.input_modification import (convert_input_to_dictionary,
                                                deep_get,
												reverse_parameter_to_string,
												Inp_Wrapper)

from pyH2A.Utilities.Analysis_Utilities.analysis_utilities import (check_output_file,
                                                                   format_parameter_value,
                                                                   select_non_reference_value,
                                                                   read_dependent_variable,
                                                                   process_parameters,
                                                                   save_results_tables,
                                                                   substitute_parameters,
                                                                   substitute_parameters_and_run)
from pyH2A.Utilities.logger import collect_warnings, log_warnings


from pyH2A.Utilities.output_utilities import (make_bold, 
											  insert_image, 
											  Figure_Lean)

logger = logging.getLogger(__name__)

def _mc_response_worker(values: np.ndarray,
                        inp: dict,
						parameters: dict,
						dependent_variable: dict,
						optimization: Optimization_Analysis = None) -> np.ndarray:
	'''Evaluate the model for each set of parameter values.

	Worker function for parallel execution.

	Parameters
	----------
	values : ndarray
		2D array of parameter values, one row per model evaluation (the
		column of each parameter is given by its 'Index').
	inp : dict
		Input dictionary of the model.
	parameters : dict
		Parameters which are varied, as returned by
		:func:`~pyH2A.Utilities.Analysis_Utilities.analysis_utilities.process_parameters`.
	dependent_variable : dict
		Dependent variable, as returned by
		:func:`~pyH2A.Utilities.Analysis_Utilities.analysis_utilities.read_dependent_variable`.
	optimization : Optimization_Analysis, optional
		Optimization which is performed for each row of `values`. If
		None, the model is only evaluated once per row.

	Returns
	-------
	ndarray
		2D array with one row for each row of `values`. The last column
		contains the value of the dependent variable (in its unit). With
		an optimization, it is preceded by the optimized parameter values
		and the number of model evaluations, and the dependent variable
		is NaN if the optimization did not complete successfully.
	'''

	response_rows = []

	# Iterating over each 1D array of parameter values in 2D `values` array
	for value_array in values:
		if optimization is None:
			result = substitute_parameters_and_run(parameters,
			                                       value_array,
												   inp,
												   dependent_variable)
			response_rows.append([result])
		else:
			sample_inp = substitute_parameters(parameters, value_array, inp)
			optimal_values, optimal_result, optimizer_result = optimization.optimize(sample_inp)

			if not optimizer_result.success:
				optimal_result = np.nan

			response_rows.append([*optimal_values, optimizer_result.nfev, optimal_result])

	return np.asarray(response_rows)

def _evaluate_batch(values: np.ndarray,
                    inp: dict,
                    parameters: dict,
                    dependent_variable: dict,
                    optimization: Optimization_Analysis | None = None) -> tuple[np.ndarray, dict]:
	'''Evaluate a batch of samples and collect their warnings.

	Messages which are logged in a worker process do not reach the log of
	the main process, so that they are returned with the results.

	Parameters
	----------
	values : np.ndarray
		2D array with one row of parameter values for each sample.
	inp : dict
		Input dictionary of the model.
	parameters : dict
		Parameters which are varied.
	dependent_variable : dict
		Path and unit of the dependent variable.
	optimization : Optimization_Analysis or None, optional
		Optimization which is performed for every sample.

	Returns
	-------
	response_values : np.ndarray
		2D array returned by `_mc_response_worker()`.
	warnings : dict
		Collected warnings, see `collect_warnings()`.
	'''

	with collect_warnings() as warnings:
		response_values = _mc_response_worker(
			values,
			inp,
			parameters,
			dependent_variable,
			optimization,
		)

	return response_values, warnings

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
		If True, logarithmic normalization is used instead of linear
		normalization.

	Returns
	-------
	float or ndarray
		Normalized parameter value(s).

	Examples
	--------
	>>> normalize_parameter(15., base = 10., limit = 20.)
	0.5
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
		Fraction of the range (upper - lower limit) by which both limits
		are extended.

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
		Position of the label in axis fraction coordinates, in the
		corner of the plot in which the base case is located.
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


def _describe_parameter(parameter):
	'''Collect the properties which identify a parameter in a results file.

	Parameters
	----------
	parameter : dict
		Entry of the dictionary returned by `process_parameters()`.

	Returns
	-------
	path : str
		Path to the parameter.
	parameter_type : str
		Type of the parameter values ('value' if not specified, as for
		optimized parameters).
	value_range : list of float
		Lower and upper value.

	Examples
	--------
	>>> _describe_parameter({
	...     'Parameter': ['Photovoltaic', 'Efficiency', 'Value'],
	...     'Type': 'value',
	...     'Values': np.array([0.2, 0.3]),
	... })
	('Photovoltaic > Efficiency > Value', 'value', [0.2, 0.3])
	'''

	path = reverse_parameter_to_string(parameter['Parameter'])
	value_range = parameter['Values'].tolist()

	return path, parameter.get('Type', 'value'), value_range


class Monte_Carlo_Analysis:
	'''Monte Carlo analysis of a pyH2A model.

	The dependent variable can be e.g. the levelized cost or a life
	cycle impact.

	Parameters 
	----------
	Display Parameters > Name > Value : str, optional
		Name of the model shown in plots. Default is `Model`.
	Display Parameters > Color > Value : str, optional
		Color of the model in plots. Default is `darkgreen`.
	Dependent variable > [...] > Path to variable : str
		Path to the dependent variable in the model (top key > middle
		key > bottom key format, e.g. Dependent Variables > Levelized
		cost > Value). The row name is the display name of the dependent
		variable. If several rows are given, the first one is used.
	Dependent variable > [...] > Variable unit : str
		Unit in which the dependent variable is analyzed and reported
		(e.g. USD/kg[H2]).
	Dependent variable > [...] > Target range : str
		Target range of the dependent variable (in `Variable unit`)
		specified in the following format: lower value; higher value
		(e.g. "1.5; 1.6").
	Monte_Carlo_Analysis > Samples > Value : int
		Number of samples for Monte Carlo analysis.
	Monte_Carlo_Analysis > Random seed > Value : int, optional
		Seed for the random number generator used to sample the
		parameter values. With a seed, the samples (and hence the
		results) are reproducible. Without a seed, a random seed is
		drawn, so that the samples differ between runs. The seed is
		stored in the results file.
	Monte_Carlo_Analysis > Output File > Value : str, optional
		Path to location where output file (NumPy ".npz" file)
		containing Monte Carlo analysis results should be saved.
	Monte_Carlo_Analysis > Input File > Value : str, optional
		Path to location of file (".npz" file written via `Output File`)
		containing Monte Carlo analysis results that should be read
		(instead of performing the Monte Carlo analysis).
	Monte_Carlo_Analysis > Optimize at every point > Value : str, optional
		If 'True', the parameters in `Parameters - Optimization_Analysis`
		are optimized for every sample, using the settings in
		`Optimization_Analysis`. The dependent variable of a sample is
		then its value at the optimum. Samples whose optimization does
		not complete successfully are excluded from the results. Default
		is 'False'.
	Parameters - Monte_Carlo_Analysis > [...] > Parameter path : str
		Path to parameter in input file (top key > middle key > bottom
		key format, without braces and unit, e.g. Photovoltaic >
		Efficiency > Value). The row name is the display name of the
		parameter, e.g. used for axis labels. Results read via `Input
		File` are matched with the parameters by their path, so that
		parameters can be renamed and reordered.
	Parameters - Monte_Carlo_Analysis > [...] > Type : str
		Type of parameter values. If `Type` is 'value', provided values are
		used as is. If `Type` is 'factor', provided values are multiplied 
		with base value of parameter in input file.
	Parameters - Monte_Carlo_Analysis > [...] > Values : str
		Value range for parameter in Monte Carlo analysis. Specified in
		following format: upper limit; lower limit (order is
		irrelevant). Instead of actual values, 'Base' or 'Reference' can
		be used to retrieve base value of parameter in input file as one
		of the values. E.g. 'Base; 20%'. For parameters of type
		'factor', the base value is a factor of 1 (e.g. '1; 1.5').

	Attributes
	----------
	dependent_variable : dict
		Dependent variable, see
		:func:`~pyH2A.Utilities.Analysis_Utilities.analysis_utilities.read_dependent_variable`.
	parameters : dict
		Varied parameters, see
		:func:`~pyH2A.Utilities.Analysis_Utilities.analysis_utilities.process_parameters`.
	results : ndarray
		2D array with one row per sample, containing the parameter
		values (column of each parameter given by its 'Index'), the
		optimized parameter values (if `Optimize at every point` is
		'True') and the value of the dependent variable (last column).
	optimization : Optimization_Analysis or None
		Optimization which is performed for every sample, None if
		`Optimize at every point` is not 'True'.
	optimization_success : ndarray
		Whether the optimization of each sample completed successfully
		(only if optimizations were performed).
	optimization_evaluations : ndarray
		Number of model evaluations of the optimization of each sample
		(only if optimizations were performed).
	target_range : ndarray
		Target range of the dependent variable.
	random_seed : int
		Seed of the random number generator with which the samples were
		drawn.
	target_range_data : ndarray
		Rows of `results` within the target range, sorted by the
		dependent variable.
	distances : ndarray
		Development distances of the samples in `target_range_data`.
	settings : dict
		Settings of the Monte Carlo analysis, see `Monte_Carlo_Analysis`
		table in input file.

	Notes
	-----
	`Parameters - Monte_Carlo_Analysis` contains parameters which are to be varied in
	Monte Carlo Analysis. For each sample, the parameter values are drawn from uniform
	distributions within their value ranges and the model is evaluated (in parallel
	on all available CPUs). Order of parameters can be changed, which for example
	affects the mapping onto different axis in `plot_colored_scatter` (first parameter
	is on x axis, second on y axis, etc.). The name of parameters is displayed during plotting.

	Afterwards, the samples within the target range of the dependent
	variable are selected and their development distances (normalized
	distances of the parameter values from their base values, see
	:func:`~pyH2A.Analysis.Monte_Carlo_Analysis.calculate_distance`) are
	calculated. The results are visualized using the plotting methods,
	which can be requested in a `Methods - Monte_Carlo_Analysis` table.
	'''

	def __init__(self, input_file, run = True):
		self.optimization = None
		self._set_up()
		if run:
			self._run(input_file)

	def _set_up(self):

		self.input_dict = {
			'Display Parameters': {
				'Name': {
					'Value': {
						'type': {str},
					},
					'optional': True,
					'description': 'Name of the model shown in plots.',
				},
				'Color': {
					'Value': {
						'type': {str},
					},
					'optional': True,
					'description': 'Color of the model in plots.',
				},
			},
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
					'description': (
						'The dependent variable to be analyzed, e.g. levelized cost or '
						'kg[CO2-eq]/kg[H2], including the unit and label (used for '
						'plotting). Also, the target range for the dependent variable is '
						'specified as a string in the format "lower; upper" (e.g. "1.5; '
						'1.54") in the units of the dependent variable. If several rows are '
						'given, the first one is used.'
					),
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
					'description': (
						'Seed for the random number generator used to sample the parameter '
						'values. With a seed, the samples (and hence the results) are '
						'reproducible. Without a seed, a random seed is drawn. The seed is '
						'stored in the results file.'
					),
				},
				'Output File': {
					'Value': {
						'type': {str}
					},
					'optional': True,
					'description': (
						'Path to location where output file (NumPy ".npz" file) containing '
						'newly computed Monte Carlo analysis results should be saved.'
					),
				},
				'Input File': {
					'Value': {
						'type': {str}
					},
					'optional': True,
					'description': (
						'Path to location of input file (".npz" file written via "Output '
						'File") containing already computed Monte Carlo analysis results. '
						'If specified, these results are read instead of performing the '
						'Monte Carlo analysis.'
					),
				},
				'Optimize at every point': {
					'Value': {
						'type': {str},
						'options': {'True', 'False'},
					},
					'optional': True,
					'description': (
						'If "True", the parameters in "Parameters - Optimization_Analysis" '
						'are optimized for every sample, using the settings in '
						'"Optimization_Analysis".'
					),
				},
			},
			'Parameters - Monte_Carlo_Analysis': {
				'<...>': {
					'Parameter path': {
						'type': {str},
					},
					'Type': {
						'type': {str},
						'options': {'value', 'factor'},
					},
					'Values': {
						'type': {str},
					},
					'description': (
						'The parameters to be varied in the Monte Carlo analysis. '
						'"Parameter path": The path to the parameter in the input file is '
						'specified (without braces and units since the parameter is '
						'adjusted directly in place). "Type": The type of the parameter is '
						'specified as either "value" or "factor". If `Type` is "value", '
						'provided values are used as is. If `Type` is "factor", provided '
						'values are multiplied with base value of parameter in input file. '
						'"Values": value range for parameter in Monte Carlo analysis. '
						'Specified in following format: upper limit; lower limit (order is '
						'irrelevant). Instead of actual values, "Base" or "Reference" can '
						'be used to retrieve base value of parameter in input file as one '
						'of the values. E.g. "Base; 20%". For parameters of type "factor", '
						'the base value is a factor of 1 (e.g. "1; 1.5"). If Monte Carlo '
						'results are read from a provided input file, they are matched with '
						'the parameters by "Parameter path", so that the display name and '
						'position of a parameter in the `Parameters - Monte_Carlo_Analysis` '
						'table can be changed.'
					),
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

		# The input is kept for further model evaluations, e.g. by
		# `target_range_2D_region()`.
		self.inp = inp
		self.input_file = input_file

		# Set color and display name for plotting (based on 'Display Parameters' table in input file, if specified)
		self.color = deep_get(self.inp_resolved, 'Display Parameters', 'Color', 'Value', default = 'darkgreen')
		self.display_name = deep_get(self.inp_resolved, 'Display Parameters', 'Name', 'Value', default = 'Model')

		self.dependent_variable = read_dependent_variable(
			self.inp_resolved['Dependent variable'],
			keys = ['Path to variable', 'Variable unit', 'Target range'],
		)
		self.target_range = self.dependent_variable['Target range']
		self.parameters = process_parameters(
			self.inp_resolved['Parameters - Monte_Carlo_Analysis'],
			inp,
			keys = ['Parameter path', 'Values', 'Type'],
		)

		self.settings = self.inp_resolved['Monte_Carlo_Analysis']

		if deep_get(self.settings, 'Optimize at every point', 'Value') == 'True':
			self.read_optimization(inp)

		if 'Input File' in self.settings:
			self.read_results(self.settings['Input File']['Value'])
		else:
			check_output_file('Monte_Carlo_Analysis', self.settings)
			self.values = self.generate_random_values()

			# Checked before the simulation, so that an invalid value range
			# does not cause an error after a long run.
			self.check_parameter_integrity(self.values)
			self.perform_full_monte_carlo(inp)

			if 'Output File' in self.settings:
				self.save_results(self.settings['Output File']['Value'])

			if len(self.results) == 0:
				raise ValueError(
					"No optimization of the Monte Carlo samples completed successfully, see "
					"'Optimization_Analysis > Maximum iterations'."
				)

		# Check integrity of parameters in Monte Carlo results,
		# select datapoints within target range,
		# determine principal components and calculate development distances
		self.check_parameter_integrity(self.results)
		self.target_range_components()
		self.determine_principal_components()
		self.development_distance()
		self.full_distance_response_relationship()

	def read_optimization(self, inp):
		'''Read the optimization which is performed for every sample.

		Parameters
		----------
		inp : dict
			Input dictionary of the model.

		Raises
		------
		ValueError
			If a parameter is both varied and optimized, since the
			optimizer would overwrite the sampled value.

		Notes
		-----
		The optimization is stored in `self.optimization`.
		'''

		self.optimization = Optimization_Analysis(None, run = False)
		self.optimization.read_input(inp)

		varied_paths = [parameter['Parameter'] for parameter in self.parameters.values()]

		for name, parameter in self.optimization.parameters.items():
			if parameter['Parameter'] in varied_paths:
				path = reverse_parameter_to_string(parameter['Parameter'])
				raise ValueError(
					f"'Parameters - Optimization_Analysis > {name}' ({path}) is also "
					"varied in 'Parameters - Monte_Carlo_Analysis'."
				)

	def generate_random_values(self):
		'''Draw random values of all parameters from uniform distributions.

		Returns
		-------
		values : ndarray
			2D array with one row per sample. The column of each
			parameter is given by its 'Index'.

		Notes
		-----
		The seed is read from 'Monte_Carlo_Analysis > Random seed > Value'
		and stored in `self.random_seed`. If it is not specified, a seed is
		drawn, so that every run can be reproduced from its results file.
		All samples of a parameter are drawn at once, in the order of the
		parameters table.
		'''

		samples = self.settings['Samples']['Value']

		if 'Random seed' in self.settings:
			self.random_seed = self.settings['Random seed']['Value']
		else:
			self.random_seed = int(np.random.default_rng().integers(MAXIMUM_RANDOM_SEED))

		random_generator = np.random.default_rng(self.random_seed)
		values = np.empty((samples, len(self.parameters)))

		for parameter in self.parameters.values():
			lower_value, upper_value = parameter['Values']
			values[:, parameter['Index']] = random_generator.uniform(
				lower_value,
				upper_value,
				samples,
			)

		return values

	def perform_monte_carlo_multiprocessing(self, 
	                                        inp, 
											values, 
											return_full_array = True):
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
			variations and all columns returned by `_mc_response_worker()` is returned.
			Otherwise, a 1D array containing only target response values is returned.

		Returns
		-------
		ndarray
			If `return_full_array` is True: 2D array with one row per sample, containing the
			sampled parameter values and the columns returned by `_mc_response_worker()`, with
			the response in the final column.
			Otherwise: 1D array of response values only.

		Notes
		-----
		The first sample is evaluated on its own before the workers start, since it
		initialises objects on disk that the parallel runs read. Its result is the
		first entry of the returned results; row order always matches `values`.
		'''

		# First sample runs alone: it initialises the objects on disk read by the workers
		first_result, first_warnings = _evaluate_batch(values[:1], 
		                                   inp, 
										   self.parameters, 
										   self.dependent_variable,
										   self.optimization)

		remaining = values[1:]
		batch_results = []
		batch_warnings = [first_warnings]

		if len(remaining) > 0:
			# os.process_cpu_count() is only available for Python >= 3.13.
			count_cpus = getattr(os, 'process_cpu_count', os.cpu_count)
			available_cpus = count_cpus() or 1
			max_workers = min(available_cpus, len(remaining))

			# ~10 batches per worker, so progress is reported regularly during the run
			value_batches = np.array_split(remaining, min(10 * max_workers, len(remaining)))
			batch_results = [None] * len(value_batches)
			samples_done = len(first_result)

			logger.info(
				'Running Monte Carlo simulation (%d samples across %d workers)...',
				len(values),
				max_workers,
			)

			with concurrent.futures.ProcessPoolExecutor(max_workers = max_workers) as executor:
				future_to_batch_index = {
					executor.submit(_evaluate_batch, 
					                batch, 
                                    inp, 
                                    self.parameters, 
                                    self.dependent_variable,
                                    self.optimization): batch_index
					for batch_index, batch in enumerate(value_batches)
				}

				for future in concurrent.futures.as_completed(future_to_batch_index):
					batch_index = future_to_batch_index[future]
					batch_results[batch_index], warnings = future.result()
					batch_warnings.append(warnings)
					samples_done += len(batch_results[batch_index])
					logger.info(
						f'  {samples_done}/{len(values)} samples done ({samples_done / len(values):.0%})',
						extra = {'console_only': True},
					)

		log_warnings(batch_warnings)
		response_values = np.concatenate([first_result, *batch_results])

		if return_full_array is True:
			return np.c_[values, response_values]
		else:
			return response_values[:, -1]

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
			2D array containing the parameter values, the optimized
			parameter values (if any) and the value of the dependent
			variable (last column) for each sample.

		Notes
		-----
		Samples whose optimization did not complete successfully are not
		included, see `exclude_unsuccessful_optimizations()`.
		'''

		start = timer()

		results = self.perform_monte_carlo_multiprocessing(inp, self.values)

		end = timer()
		logger.info('Time Monte Carlo Multi: %s', end - start)

		if self.optimization is None:
			self.results = results
		else:
			self.results = self.exclude_unsuccessful_optimizations(results)

	def exclude_unsuccessful_optimizations(self, results):
		'''Remove samples whose optimization did not complete successfully.

		A warning with the parameter values is printed for each of them.

		Parameters
		----------
		results : ndarray
			2D array with one row per sample, containing the parameter
			values, the optimized parameter values, the number of model
			evaluations and the value of the dependent variable (not
			finite if the optimization was not successful).

		Returns
		-------
		ndarray
			Rows of the successful optimizations, without the number of
			model evaluations.

		Notes
		-----
		The success and the number of model evaluations of all samples are
		stored in `self.optimization_success` and
		`self.optimization_evaluations`.

		Examples
		--------
		With one varied and one optimized parameter, where the
		optimization of the second sample was not successful:

		>>> monte_carlo.exclude_unsuccessful_optimizations(np.array([
		...     [0.2, 760., 120., 1.3],
		...     [0.3, 780., 150., np.nan],
		... ]))
		Warning: The optimization of sample 2 did not complete successfully. \
It is excluded from the results (PV efficiency: 0.3).
		array([[2.0e-01, 7.6e+02, 1.3e+00]])
		'''

		self.optimization_success = np.isfinite(results[:, -1])
		self.optimization_evaluations = results[:, -2].astype(int)

		for index in np.flatnonzero(~self.optimization_success):
			parameter_values = [
				f"{name}: {results[index, parameter['Index']]}"
				for name, parameter in self.parameters.items()
			]
			logger.warning(
				'The optimization of sample %d did not complete successfully. '
				'It is excluded from the results (%s).',
				index + 1,
				', '.join(parameter_values),
			)

		return np.delete(results, -2, axis = 1)[self.optimization_success]

	def save_optimization_report(self, file_name):
		'''Save a report on the optimizations of all samples as text file.

		Parameters
		----------
		file_name : str
			Path to the report.

		Notes
		-----
		The report contains the number of successful optimizations,
		statistics on the number of model evaluations per sample
		(including unsuccessful optimizations), and the parameter values
		of the samples whose optimization was not successful.
		'''

		evaluations = self.optimization_evaluations
		summary = {
			'Samples': {'Value': len(evaluations)},
			'Successful optimizations': {'Value': np.sum(self.optimization_success)},
			'Unsuccessful optimizations': {'Value': np.sum(~self.optimization_success)},
			'Mean model evaluations per sample': {'Value': np.mean(evaluations)},
			'Minimum model evaluations per sample': {'Value': np.min(evaluations)},
			'Maximum model evaluations per sample': {'Value': np.max(evaluations)},
			'Total model evaluations': {'Value': np.sum(evaluations)},
		}
		unsuccessful_samples = {}

		for index in np.flatnonzero(~self.optimization_success):
			unsuccessful_samples[f'Sample {index + 1}'] = {
				name: self.values[index, parameter['Index']]
				for name, parameter in self.parameters.items()
			}

		tables = {
			'Optimization at every point': summary,
			'Samples without successful optimization': unsuccessful_samples,
		}
		save_results_tables(file_name, tables, self.input_file)

	def describe_optimization(self):
		'''Collect the properties of the optimization for the results file.

		Returns
		-------
		dict
			Direction of the optimization and paths and bounds of the
			optimized parameters, in the order of their columns in
			`self.results`. Empty if no optimization is performed.

		Examples
		--------
		With the PV power as the only optimized parameter:

		>>> monte_carlo.describe_optimization()
		{'optimization_direction': 'minimize',
		 'optimized_paths': ['Photovoltaic > Nominal power > Value'],
		 'optimized_value_ranges': [[500, 3000]]}
		'''

		if self.optimization is None:
			return {}

		descriptions = [
			_describe_parameter(parameter) for parameter in self.optimization.parameters.values()
		]

		return {
			'optimization_direction': self.optimization.settings['Direction']['Value'],
			'optimized_paths': [path for path, _, _ in descriptions],
			'optimized_value_ranges': [value_range for _, _, value_range in descriptions],
		}

	def save_results(self, file_name):
		'''Save the Monte Carlo results to a NumPy ".npz" file.

		Parameters
		----------
		file_name : str
			Path to the results file (NumPy appends ".npz" if missing).

		Notes
		-----
		If the parameters were optimized for every sample, a report on the
		optimizations is saved next to the results file, with the suffix
		"_Optimization.txt" instead of ".npz" (see
		`save_optimization_report()`).

		The file contains the arrays `results` (one row per sample, the last
		column contains the dependent variable), `dependent_variable` (label
		of the dependent variable) and, for each parameter column, `names`,
		`paths`, `types` and `value_ranges`. If the parameters were
		optimized for every sample, `results` contains the optimal values
		between the varied parameters and the dependent variable, described
		by `optimized_names`, `optimized_paths`, `optimized_value_ranges`
		and `optimization_direction`. Metadata: `random_seed`,
		`input_file`, `timestamp` (time of saving), `pyH2A_version` and
		`numpy_version`. It can be read with ``numpy.load()``.
		'''

		descriptions = [_describe_parameter(parameter) for parameter in self.parameters.values()]
		paths, types, value_ranges = zip(*descriptions)
		current_time = datetime.now().astimezone()
		optimization_entries = self.describe_optimization()

		if self.optimization is not None:
			optimization_entries['optimized_names'] = list(self.optimization.parameters)
			self.save_optimization_report(f"{file_name.removesuffix('.npz')}_Optimization.txt")

		np.savez(
			file_name,
			results = self.results,
			dependent_variable = self.dependent_variable['Label'],
			names = list(self.parameters),
			paths = paths,
			types = types,
			value_ranges = value_ranges,
			random_seed = self.random_seed,
			input_file = str(self.input_file),
			timestamp = current_time.isoformat(timespec = 'seconds'),
			pyH2A_version = __version__,
			numpy_version = np.__version__,
			**optimization_entries,
		)

	def get_output(self) -> dict:
		'''Get the results which are written to the output file.

		Returns
		-------
		dict
			Random seed, dependent variable and samples. Each row of
			'Samples' is one sample, with its columns given by
			'Columns'.
		'''

		columns = list(self.parameters)

		if self.optimization is not None:
			columns.extend(self.optimization.parameters)

		columns.append(self.dependent_variable['Name'])

		return {
			'Random seed': self.random_seed,
			'Dependent variable': self.dependent_variable['Name'],
			'Unit': self.dependent_variable['Unit'],
			'Columns': columns,
			'Samples': self.results,
		}

	def map_parameters_to_columns(self,
								  stored_parameters,
								  file_name):
		'''Set 'Index' of each parameter to its column in a results file.

		Parameters
		----------
		stored_parameters : list of tuple
			Path, type and value range of the parameter in each column,
			see `_describe_parameter()`.
		file_name : str
			Path to the results file, used in error messages.

		Raises
		------
		ValueError
			If a parameter is not stored in the results file, or a
			column of the results file is not used by exactly one
			parameter.

		Notes
		-----
		Names are not compared, so that parameters can be renamed and
		reordered in the input file without repeating the simulation.

		Examples
		--------
		With 'PV efficiency' as the only parameter in the input file:

		>>> stored = [('Photovoltaic > Efficiency > Value', 'value', [0.2, 0.3])]
		>>> monte_carlo.map_parameters_to_columns(stored, 'results.npz')
		>>> monte_carlo.parameters['PV efficiency']['Index']
		0
		'''

		for name, parameter in self.parameters.items():
			description = _describe_parameter(parameter)

			if description not in stored_parameters:
				raise ValueError(
					f"'Parameters - Monte_Carlo_Analysis > {name}' {description} "
					f"is not stored in '{file_name}', which contains {stored_parameters}."
				)

			parameter['Index'] = stored_parameters.index(description)

		used_columns = sorted(parameter['Index'] for parameter in self.parameters.values())

		if used_columns != list(range(len(stored_parameters))):
			raise ValueError(
				f"'Parameters - Monte_Carlo_Analysis' uses the columns {used_columns} "
				f"of '{file_name}', but has to use each of its {len(stored_parameters)} "
				"parameter columns once."
			)

	def read_results(self, file_name):
		'''Read Monte Carlo results saved by `save_results()`.

		Parameters
		----------
		file_name : str
			Path to the results file.

		Raises
		------
		ValueError
			If the dependent variable, the parameters or the optimization
			in the results file do not match those in the input file.

		Notes
		-----
		The results are stored in `self.results` and the seed with which the
		samples were drawn in `self.random_seed`.
		'''

		with np.load(file_name) as data:
			self.results = data['results']
			self.random_seed = data['random_seed'].item()
			stored_label = data['dependent_variable'].item()
			paths = data['paths'].tolist()
			types = data['types'].tolist()
			value_ranges = data['value_ranges'].tolist()
			stored_optimization = {
				key: data[key].tolist()
				for key in ['optimization_direction', 'optimized_paths', 'optimized_value_ranges']
				if key in data
			}

		label = self.dependent_variable['Label']

		if stored_label != label:
			raise ValueError(
				f"'Dependent variable' is '{label}' in the input file, "
				f"but '{stored_label}' in '{file_name}'."
			)

		optimization = self.describe_optimization()

		if stored_optimization != optimization:
			raise ValueError(
				f"The optimization at every point is {optimization} in the input file, "
				f"but {stored_optimization} in '{file_name}'."
			)

		stored_parameters = list(zip(paths, types, value_ranges))
		self.map_parameters_to_columns(stored_parameters, file_name)

	def check_parameter_integrity(self, values):
		'''Checking that parameters in `self.results` are within 
		ranges specified in `self.parameters['Values']`.

		Parameters
		----------
		values : ndarray
			2D array of parameter values (column of each parameter given
			by its 'Index').

		Raises
		------
		AssertionError
			If a parameter value is outside of the value range of the
			parameter, or reference or limit value are not part of the
			value range.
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

	def generate_parameter_string_table(self, 
	                                    base_string = 'Base', 
										limit_string = 'Limit', 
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
			reference_value = format_parameter_value(value['Reference'], value, format_cutoff)
			limit_value = format_parameter_value(value['Limit'], value, format_cutoff)

			string = key + ': ' + reference_value + r'$\rightarrow$' + limit_value + '\n'
			self.parameter_string += string

			self.parameter_table['Table Data'].append([key, reference_value, 
													   r'$\longrightarrow$', limit_value])
			self.parameter_table['Row Labels'].append(key)


	def render_parameter_table(self, 
	                           ax, 
							   xpos = 1.05, 
							   ypos = 0.0, 
							   height = 1.0, 
							   colWidths = [0.55, 0.25, 0.07, 0.25],
							   left_pad = 0.01, 
							   edge_padding = 0.02, 
							   fontsize = 12, 
							   base_string = 'Base',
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

	def target_range_components(self):
		'''Select the samples within the target range.

		Raises
		------
		ValueError
			If no sample is within the target range.

		Notes
		-----
		The rows of `self.results` within the target range (bounds included)
		are stored in `self.target_range_data`, sorted by the dependent
		variable.
		'''

		results_sorted = self.results[np.argsort(self.results[:, -1])]
		dependent_values = results_sorted[:, -1]

		above_lower_bound = dependent_values >= np.amin(self.target_range)
		below_upper_bound = dependent_values <= np.amax(self.target_range)
		self.target_range_data = results_sorted[above_lower_bound & below_upper_bound]

		if self.target_range_data.size == 0:
			raise ValueError(
				f"None of the {len(self.results)} Monte Carlo samples is within "
				f"'Dependent variable > {self.dependent_variable['Name']} > Target range' "
				f"({self.target_range} {self.dependent_variable['Unit']})."
			)

	def determine_principal_components(self):
		'''Converting parameters to list sorted by input index.

		Returns
		-------
		self.principal : list
			Parameter names, in the order of the parameters table
			(`Input Index`).
		self.base_case : list
			Reference values of the parameters, in the order of the
			columns of `self.results` (`Index`).
		'''

		# placeholder for actual PCA
		# parameter/principal component class instead of dict
		# map PCs to W, X, Y, Z?

		self.principal = [None] * len(self.parameters)
		self.base_case = [None] * len(self.parameters)

		for key, parameter in self.parameters.items():
			self.principal[parameter['Input Index']] = key
			self.base_case[parameter['Index']] = parameter['Reference']

	def target_range_2D_region(self, grid_points = 15):
		'''Determining largest region spanned by first two parameters within which
		target range can be achieved.

		Parameters
		----------
		grid_points : int, optional
			Number of grid points to determine density of grid evaluation.

		Returns
		-------
		target_range_2D_region : dict
			Dict of ndarrays with information of target range 2D region:
			the grid values of the first two parameters ('Grid Values',
			output of `numpy.meshgrid`) and the corresponding values of
			the dependent variable ('Dependent Variable 2D').

		Notes
		-----		
		Model is evaluated on grid spanned by first two parameters (density of grid is controlled by 
		grid_points), other parameters are set to limit (non-reference) values.
		If `Optimize at every point` is 'True', the optimization is performed at every grid point.
		Grid points whose optimization does not complete successfully are left blank in the plot.
		Output is a dictionary, which can be used to overlay
		target range region onto scatter ploting using plt.contourf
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

				parameter['Target Range'] = {}
				parameter['Target Range']['Range'] = self.target_range
				parameter['Target Range']['Used Value'] = used_value

		grid_values = np.meshgrid(*grid_axes)
		grid_values_ravel = np.c_[[np.ravel(i) for i in grid_values]].T

		for idx, idx_input in grid_idx:
			values[:,idx] = grid_values_ravel[:,idx_input]

		self.check_parameter_integrity(values)	

		response = self.perform_monte_carlo_multiprocessing(
			self.inp,
			values,
			return_full_array = False,
		)
		number_of_missing_points = np.sum(np.isnan(response))

		if number_of_missing_points > 0:
			logger.warning(
				'No result was obtained for %d of %d grid points of the target region.',
				number_of_missing_points,
				len(response),
			)

		response_2D = np.reshape(response, (grid_points, grid_points))

		return {
			'Grid Values': grid_values,
			'Dependent Variable 2D': response_2D,
		}

	def development_distance(self, 
	                         metric = 'cityblock', 
							 log_normalize = False, 
							 sum_distance = False):
		'''Calculation of development distance for models within target range.

		Parameters
		----------
		metric: str, optional
			Metric used for distance calculation, defaults to `cityblock`.
		log_normalize : bool, optional
			Flag to control if log normalization is used instead of
			linear normalization.
		sum_distance : bool, optional
			Flag to control if distance is calculated by simply summing
			individual normalized values (see
			:func:`~pyH2A.Analysis.Monte_Carlo_Analysis.calculate_distance`).

		Returns
		-------
		self.distances: ndarrray
			Array containing distances for models within target range.
		self.target_distances_sorted : ndarray
			Rows of `self.target_range_data` with their distance
			appended as last column, sorted by distance.
		self.shortest_target_distance : dict
			Parameter values, optimized parameter values (if any), value
			of the dependent variable (keyed by its name) and distance of
			the model within the target range with the shortest distance.

		Notes
		-----
		The euclidean or cityblock distance in n-dimensional space of each Monte Carlo simulation datapoint within 
		the target range to the reference point is calculated and stored in self.distances.
		Parameter ranges and the reference parameters are scaled to be within a n-dimensional unit cube.
		Distances are normalized by the number of dimensions, so that the maximum distance is always 1.'''

		self.distances = calculate_distance(self.target_range_data, self.parameters, 
											self.principal, metric = metric,
											log_normalize = log_normalize,
											sum_distance = sum_distance)

		target_distances = np.c_[self.target_range_data, self.distances]
		self.target_distances_sorted = target_distances[np.argsort(target_distances[:,-1])]

		self.shortest_target_distance = {}

		closest_sample = self.target_distances_sorted[0]

		for key, item in self.parameters.items():
			self.shortest_target_distance[key] = closest_sample[item['Index']]

		if self.optimization is not None:
			optimized_values = closest_sample[len(self.parameters):-2]
			self.shortest_target_distance.update(zip(self.optimization.parameters, optimized_values))

		self.shortest_target_distance[self.dependent_variable['Name']] = closest_sample[-2]
		self.shortest_target_distance['Distance'] = closest_sample[-1]

	def full_distance_response_relationship(self, 
	                                    metric = 'cityblock', 
										reduction_factor = 25, 
										poly_order = 4, 
										log_normalize = False, 
										sum_distance = False):
		'''Calculation of development distance for all datapoints from Monte Carlo Analysis and
		calculation of Savitzky-Golay filter.

		Parameters
		----------
		metric : str, optional
			Distance metric used for
			:func:`~pyH2A.Analysis.Monte_Carlo_Analysis.calculate_distance`
		reduction_factor : int, optional
			Determines window size for Savitzky-Golay filter (number of
			samples divided by `reduction_factor`, at least `poly_order`
			+ 1). With fewer samples than the window size, the response
			is not smoothed.
		poly_order : int, optional
			Order of polynomial for Savitzky-Golay filter
		log_normalize : bool, optional
			Flag to control if log normalization is used instead of
			linear normalization.
		sum_distance : bool, optional
			Flag to control if distance is calculated by simply summing
			individual normalized values (see
			:func:`~pyH2A.Analysis.Monte_Carlo_Analysis.calculate_distance`).

		Returns
		-------
		self.results_distances_sorted : ndarray
			Sorted array of distances for all datapoints from Monte Carlo Analysis.
		self.distances_response_savgol : ndarray
			Savitzky-Golay filter results.
		'''

		# The Savitzky-Golay filter requires an odd window length, which is
		# larger than the order of the polynomial.
		reduced_length = int(len(self.results) / reduction_factor)
		window_length = max(reduced_length, poly_order + 1)

		if window_length % 2 == 0:
			window_length += 1

		distances = calculate_distance(self.results, self.parameters, 
									   self.principal, metric = metric,
									   log_normalize = log_normalize,
									   sum_distance = sum_distance)

		results_distances = np.c_[self.results, distances]
		self.results_distances_sorted = results_distances[np.argsort(results_distances[:,-1])]

		smoothed = self.results_distances_sorted[:,-2]

		if len(smoothed) >= window_length:
			smoothed = savgol_filter(smoothed, window_length, poly_order)
	
		self.distances_response_savgol = np.c_[self.results_distances_sorted[:,-1], smoothed]

	def format_target_range_title(self, title_string):
		'''Format a plot title which states the target range.

		Parameters
		----------
		title_string : str
			Beginning of the title.

		Returns
		-------
		str
			Title with the target range and unit of the dependent
			variable.

		Examples
		--------
		With a target range of 1.5 to 1.6 USD/kg[H2]:

		>>> monte_carlo.format_target_range_title('Target range:')
		'Target range: 1.5 - 1.6 USD/kg[H2]'
		'''

		lower_bound, upper_bound = self.target_range
		unit = self.dependent_variable['Unit']

		return f'{title_string.strip()} {lower_bound} - {upper_bound} {unit}'

	def plot_colored_scatter(self, 
	                         limit_extension = 0.03,   
							 title_string = 'Target range:',
							 base_string = 'Base',
							 grid_points = 15,
							 image_kwargs = {}, 
							 plot_kwargs = {},  
							 **kwargs):
		'''Plotting colored scatter plot showing all models within target range.

		Parameters
		----------
		limit_extension: float, optional
			Amount of limit extension of axes as fraction of axis range.
		title_string : str, optional
			String for title (followed by the target range).
		base_string : str, optional
			String to label base case datapoint.
		grid_points : int, optional
			Number of grid points per axis used to determine the shaded
			target region (see
			:func:`~pyH2A.Analysis.Monte_Carlo_Analysis.Monte_Carlo_Analysis.target_range_2D_region`,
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

		kwargs = {**{'left': 0.15, 
		             'right': 0.9, 
					 'bottom': 0.11, 
					 'top': 0.88,
	 			     'fig_width': 6.4, 
					 'fig_height': 4.8, 
					 'font_size': 12,
	 			     'name': 'Monte_Carlo_Colored_Scatter'}, 
	 			  **kwargs, 
				  **plot_kwargs}

		image_kwargs = {**{'path': None, 
		                   'x': 0.5, 
						   'y': 0.8, 
						   'zoom': 0.08}, 
						**image_kwargs}

		pc = self.principal
		par = self.parameters

		figure = Figure_Lean(**kwargs)
		ax = figure.ax
		fig = figure.fig

		cm = plt.get_cmap('plasma')

		target_region = self.target_range_2D_region(grid_points = grid_points)

		contour_fill = ax.contourf(*target_region['Grid Values'],
							        target_region['Dependent Variable 2D'],
							        levels = [-np.inf, 
							                  max(self.target_range)], 
							        		  alpha = 0.1, 
											  colors = [cm(0.0)])

		# Only the varied parameters of the base case are plotted, the
		# remaining columns are filled with zeros.
		number_of_other_columns = self.target_range_data.shape[1] - len(self.base_case)
		base_case_response_appended = np.r_[self.base_case, np.zeros(number_of_other_columns)]
		target_range_data_appended = np.vstack((self.target_range_data, 
												base_case_response_appended))

		scatter = ax.scatter(target_range_data_appended[:,par[pc[0]]['Index']], 
							 target_range_data_appended[:,par[pc[1]]['Index']], 
						 	 c = target_range_data_appended[:,par[pc[2]]['Index']], 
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

		ax.annotate(make_bold(base_string), 
		            xy = (par[pc[0]]['Reference'], 
					par[pc[1]]['Reference']), 
					xytext = (xtext, ytext), 
					textcoords = 'axes fraction')

		ax.set_title(self.format_target_range_title(title_string))

		ax.grid(color = 'grey', linestyle = '--', linewidth = 0.2, zorder = 0)

		#ax.set_aspect('equal')

		if image_kwargs['path'] is not None:
			insert_image(ax = ax, **image_kwargs)

		figure.execute()

		return figure.fig

	def plot_colored_scatter_3D(self, 
	                            limit_extension = 0.03,   
							 	title_string = 'Target range:',
							 	plot_kwargs = {}, 
								**kwargs):
		'''3D colored scatter plot of models within target range.
	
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

		kwargs = {**{'fig_width': 8, 
		             'fig_height': 6, 
					 'font_size': 12,
					 'name': 'Monte_Carlo_Colored_Scatter_3D'},
				  **kwargs, 
				  **plot_kwargs}
	
		pc = self.principal
		par = self.parameters

		# Figure_Lean only creates two-dimensional axes itself.
		fig = plt.figure(figsize = (kwargs['fig_width'], kwargs['fig_height']))
		ax = fig.add_subplot(projection = '3d')
		figure = Figure_Lean(provided_figure_and_axis = (fig, ax), **kwargs)

		scatter = ax.scatter(self.target_range_data[:,par[pc[0]]['Index']], 
							 self.target_range_data[:,par[pc[1]]['Index']],  
							 self.target_range_data[:,par[pc[3]]['Index']], 
							 c = self.target_range_data[:,par[pc[2]]['Index']], 
							 cmap = 'plasma', depthshade = False)
	
		colorbar = fig.colorbar(scatter, 
		                        ax=ax, 
								shrink = 0.9, 
								pad = 0.15)

		ax.set_xlim(extend_limits(par[pc[0]]['Values'], limit_extension))
		ax.set_ylim(extend_limits(par[pc[1]]['Values'], limit_extension))
		ax.set_zlim(extend_limits(par[pc[3]]['Values'], limit_extension))
		scatter.set_clim(par[pc[2]]['Values'])

		ax.set_xlabel(pc[0])
		ax.set_ylabel(pc[1])
		ax.set_zlabel(pc[3])
		colorbar.set_label(pc[2])

		ax.set_title(self.format_target_range_title(make_bold(title_string)))
	
		ax.grid(color = 'grey', 
		        linestyle = '--', 
				linewidth = 0.2, 
				zorder = 0)

		figure.execute()

		return fig

	def plot_distance_histogram(self, 
	                            ax = None, 
								bins = 25, 
								figure_lean = True, 
								xlabel = False, 
								title = True,
								xlabel_string = 'Development distance',
								ylabel_string = 'Frequency',
								title_string = 'Target range:',
								show_parameter_table = True,
								show_mu = True, 
								mu_x = 0.2, 
								mu_y = 0.5,
								table_kwargs = {}, 
								image_kwargs = {}, 
								plot_kwargs = {},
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

		kwargs = {**{'left': 0.2, 
		             'right': 0.55, 
					 'bottom': 0.25, 
					 'top': 0.85, 
					 'hspace': 0.2,
	 			     'fig_width': 11, 
					 'fig_height': 2.5, 
					 'font_size': 12,
	 			     'name': 'Monte_Carlo_Distance_Histogram'}, 
	 			  **kwargs, 
				  **plot_kwargs}

		table_kwargs = {**{'colWidths': [0.55, 0.25, 0.07, 0.25], 
		                   'format_cutoff': 7}, 
						**table_kwargs}

		image_kwargs = {**{'path': None, 
		                   'x': -0.35, 
						   'y': 0.5, 
						   'zoom': 0.08}, 
						**image_kwargs}

		if ax is None:
			figure = Figure_Lean(**kwargs)
			ax = figure.ax

		if title is True:
			ax.title.set_text(self.format_target_range_title(title_string))

		yhist, xhist, rectangle = ax.hist(self.distances, 
		                                  bins = bins, 
										  density=False, 
										  color=self.color, 
										  edgecolor = 'black')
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
			ax.annotate(f'$\\mu$ = {mu:.2f}\n$\\sigma$ = {std:.3f}', 
			            xy = (mu_x, mu_y),
						va = 'center', 
						ha = 'center', 
						xycoords = ax.transAxes)

		if image_kwargs['path'] is not None:
			insert_image(ax = ax, **image_kwargs)

		if show_parameter_table:
			self.render_parameter_table(ax, **table_kwargs)
	
		if figure_lean is True:
			figure.execute()
			return figure.fig
								
	def plot_distance_response_relationship(self, 
	                                        ax = None, 
	                                        ylim = None, 
											xlim = None, 
											figure_lean = True, 
											parameter_table = True, 
											legend_loc = 'upper left',
											log_scale = False, 
											xlabel_string = 'Development distance',
											ylabel_string = None,
											linewidth = 1.5,
											markersize = 0.2, 
											marker_alpha = 0.2,
											table_kwargs = {}, 
											image_kwargs = {}, 
											plot_kwargs = {},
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
			String for y axis label. If `None`, the label of the
			dependent variable is used.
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

		kwargs = {**{'left': 0.1, 
		             'right': 0.9, 
					 'bottom': 0.15, 
					 'top': 0.95,
	 			     'fig_width': 7, 
					 'fig_height': 4, 
					 'font_size': 12,
	 			     'name': 'Monte_Carlo_Distance_Response_Relationship'}, 
	 			  **kwargs, 
				  **plot_kwargs}

		table_kwargs = {**{'xpos': 1.4, 
		                   'height': 0.23, 
						   'edge_padding': 0.0}, 
						**table_kwargs}

		image_kwargs = {**{'path': None, 
		                   'x': 0.5, 
						   'y': 0.8, 
						   'zoom': 0.08}, 
						**image_kwargs}

		if ax is None:
			figure = Figure_Lean(**kwargs)
			ax = figure.ax

		ax.plot(self.results_distances_sorted[:,-1], 
		        self.results_distances_sorted[:,-2], '.', 
				markersize = markersize, 
				color = self.color,
				alpha = marker_alpha)
		ax.plot(self.distances_response_savgol[:,0], 
		        self.distances_response_savgol[:,1], 
				color = self.color, 
			    label = self.display_name, 
				linewidth = linewidth)

		ax.axhspan(self.target_range[0], 
		           self.target_range[1], 
				   color = 'grey', 
				   alpha = 0.7)

		if log_scale:
			ax.set_yscale('log')
			fmt = mticker.StrMethodFormatter("{x:g}")
			ax.yaxis.set_major_formatter(fmt)

		if ylim is not None:
			ax.set_ylim(ylim[0], ylim[1])
		
		if xlim is not None:
			ax.set_xlim(xlim[0], xlim[1])

		if ylabel_string is None:
			ylabel_string = self.dependent_variable['Label']

		ax.set_xlabel(xlabel_string)
		ax.set_ylabel(ylabel_string)
		ax.grid(color = 'grey', 
		        linestyle = '--', 
				linewidth = 0.2, 
				zorder = 0)
		ax.legend(loc = legend_loc)

		if parameter_table is True:
			self.render_parameter_table(ax, **table_kwargs)

		if image_kwargs['path'] is not None:
			insert_image(ax = ax, **image_kwargs)

		if figure_lean is True:
			figure.execute()
			return figure.fig

