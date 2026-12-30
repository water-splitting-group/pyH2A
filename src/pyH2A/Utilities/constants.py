import re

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

# Bottom keys which need no processing (exempted when checking if all inputs have been processed).
# Bottom keys containing any of these strings are exempted, e.g. "Usage_Unit" or "Former Value"
NO_PROCESSING_BOTTOM_KEYS = [UNIT_KEY, PATH_KEY_INPUT, PROCESSED_KEY, 'Comment', 'Full Name', 'Former']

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

### Discounted cash flow ###

# Largest deviation of the cash flow NPV from zero which is attributed to
# rounding errors, as a fraction of the revenue NPV
NPV_TOLERANCE = 1e-9

### Life cycle assessment ###

# Name of the contribution of the foreground process itself to the life cycle impacts
DIRECT_IMPACTS_NAME = 'Direct impacts'

# Number of inputs of an LCA component which are listed individually, all others are summed
LISTED_INPUTS_NUMBER = 10
OTHER_INPUTS_NAME = 'Other inputs'

### Analysis modules ###

# Entries of a value range which refer to the base value of a parameter
BASE_VALUE_KEYWORDS = ['Base', 'Reference']

# Parameter type for values which are multiplied with the base value
FACTOR_TYPE = 'factor'

# Upper limit (exclusive) for drawing a random seed, so that it fits into a 64-bit integer
MAXIMUM_RANDOM_SEED = 2**63

# Entries of a value range which contain this sign are shown as percentages in plots
PERCENT_SIGN = '%'

# Table groups whose costs occur in every year of operation. All other
# costs are given as totals over the plant lifetime.
YEARLY_COST_TABLE_GROUPS = [
    'Other Fixed Operating Cost',
    'Other Variable Operating Cost',
    'Unplanned Replacement',
]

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
    'Random seed': 'seed',
}
