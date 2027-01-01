import re
import sys

# Delimiter to separate multiple values in a cell, e.g. "{Top key > middle key > bottom key, unit} * 2"
CELL_DELIMITER = "*"

EMPTY_CELL_PLACEHOLDER = ['', ' ', 'nan', 'NaN', 'N/A', 'n/a', 'None', 'none']

# This marker indicates either a table group (when in top_key) or a wildcard row (when in middle_key). 
# It is used to indicate that the number of tables/rows is flexible and can be determined based on the content of dcf_class.inp
WILDCARD_MARKER = "<...>"

# Special middle keys 
SPECIAL_MIDDLE_KEYS = ['sum_tables']

# Key indicating if a value is optional or not
OPTIONAL_KEY = 'optional'

# Key for the description of a value
DESCRIPTION_KEY = 'description'

# These keys are not considered when constructing the resolved values 
SPECIAL_BOTTOM_KEYS = [DESCRIPTION_KEY, OPTIONAL_KEY]

# Sum tables key
SUM_TABLES_KEY = 'sum_tables'

# Keys for value-unit pairs 
VALUE_KEY = "Value"
UNIT_KEY = "Unit"
PATH_KEY_INPUT = "Path"
VALUE_SUFFIX = "_Value"
UNIT_SUFFIX = "_Unit"
PATH_SUFFIX = "_Path"

# Key (at middle level of dcf.inp) for the set of bottom keys which have been processed
PROCESSED_KEY = "Processed"

# Start of the bottom keys under which the original entries of processed bottom keys are stored
FORMER_PREFIX = "Former "

# Bottom keys which need no processing (exempted when checking if all inputs have been processed),
# as complete names and as suffixes (e.g. "Usage_Unit")
NO_PROCESSING_BOTTOM_KEYS = [UNIT_KEY, PATH_KEY_INPUT, PROCESSED_KEY, 'Comment', 'Full Name']
NO_PROCESSING_SUFFIXES = (UNIT_SUFFIX, PATH_SUFFIX)

# Specifications (checks) for values 
TYPE_KEY = 'type'
BOUNDS_KEY = 'bounds'
DIMENSION_KEY = 'dimension'
OPTIONS_KEY = 'options'


### Output inserter keys ####

INSERT_PATH_KEY = 'insert_path'
PATH_KEY_OUTPUT = 'path_key'

# key for special insertions (which are not inserted by processing the output dictionary)
SPECIAL_TOP_LEVEL_KEYS = ['special_insertions']

# Special keys (not considered while iterating through middle level of output dictionary
SPECIAL_KEYS_OUTPUT_INSERTER = [DESCRIPTION_KEY, OPTIONAL_KEY, INSERT_PATH_KEY, PATH_KEY_OUTPUT]

# Properties of values (bottom level)
INSERTED_VALUE_KEY = 'inserted_value'

# CELL_DELIMITER outside of braces (i.e. not followed by "}" before the next "{"),
# so that units of paths can contain it (e.g. "{Table > Entry > Bottom Key, kW*h}")
CELL_DELIMITER_OUTSIDE_BRACES = re.compile(re.escape(CELL_DELIMITER) + r'(?![^{]*\})')

### Analysis modules ###

# Entries of a value range which refer to the base value of a parameter
BASE_VALUE_KEYWORDS = ['Base', 'Reference']

# Relative difference up to which a value equals the base value (12.3% is not exactly 0.123)
BASE_VALUE_TOLERANCE = 1e-12

# Parameter type for values which are multiplied with the base value
FACTOR_TYPE = 'factor'

# Upper limit (exclusive) for drawing a random seed, so that it fits into a 64-bit integer
MAXIMUM_RANDOM_SEED = 2**63

# Entries of a value range which contain this sign are shown as percentages in plots
PERCENT_SIGN = '%'

# Start of the names of tables which contain the parameters of an analysis module
PARAMETERS_TABLE_PREFIX = 'Parameters - '

# Contributions below this fraction of the largest one are rounding errors and shown as 0
NEGLIGIBLE_CONTRIBUTION = 1e-10

# Factors by which the dependent variable is multiplied, since the optimizer always minimizes
OPTIMIZATION_SIGNS = {'minimize': 1, 'maximize': -1}

# Rows of the Optimization_Analysis table which are passed to
# scipy.optimize.differential_evolution, with the names of its arguments
OPTIMIZER_SETTINGS = {
    'Population size': 'popsize',
    'Maximum iterations': 'maxiter',
    'Convergence tolerance': 'tol',
    'Random seed': 'seed',
}

### Life cycle assessment ###

# Matrices with a larger estimated condition number are singular in double precision (about 4.5e15)
MAXIMUM_CONDITION_NUMBER = 1 / sys.float_info.epsilon


### Output file ###

# Version of the format of the output file, increased when existing content changes its meaning
OUTPUT_VERSION = 1

# Arrays with more values than this are stored in the array file instead of the JSON file
MAXIMUM_INLINE_ARRAY_SIZE = 100

# Keys which mark objects in the output file that JSON has no type for
QUANTITY_VALUE_KEY = 'value'
QUANTITY_UNIT_KEY = 'unit'
ARRAY_KEY = 'array'
ARRAY_FILE_KEY = 'array_file'
SET_KEY = 'set'
NUMERIC_KEYS_KEY = 'numeric_keys'
NON_FINITE_KEY = 'non_finite'

# Keys of a dictionary which stands for a Quantity, and keys which mark another object on their own
QUANTITY_KEYS = {QUANTITY_VALUE_KEY, QUANTITY_UNIT_KEY}
SINGLE_MARKER_KEYS = (ARRAY_KEY, SET_KEY, NUMERIC_KEYS_KEY, NON_FINITE_KEY)

# Endings of the names of the two output files, after the name of the input file
OUTPUT_FILE_SUFFIX = '_output.json'
ARRAY_FILE_SUFFIX = '_output_arrays.npz'
