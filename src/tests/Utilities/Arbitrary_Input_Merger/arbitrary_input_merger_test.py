import pytest
from tests.Utilities.check_dicts_for_testing import check_dicts
from pyH2A.Utilities.input_modification import convert_input_to_dictionary


@pytest.mark.parametrize(
    "case",
    [
        {
            "input": {
                "file_path": "src/tests/Utilities/Arbitrary_Input_Merger/arbitrary_input_merger_test_data/override_two.md"
            },
            "expected": {
                "Process": {
                    "Temperature": {
                        "Value": 320,
                        "Unit": "K",
                    },
                    "Pressure": {
                        "Value": 8,
                        "Unit": "bar",
                    },
                    "Owner": {
                        "Value": "LayerTwo",
                        "Unit": "-",
                    },
                    "Flow": {
                        "Value": 25,
                        "Unit": "sccm",
                    },
                },
                "Economics": {
                    "CapEx": {
                        "Value": 120,
                    },
                    "OpEx": {
                        "Value": 55,
                    },
                },
                "Input files to merge": {
                    "1": {
                        "Value": "src/tests/Utilities/Arbitrary_Input_Merger/arbitrary_input_merger_test_data/override_one.md",
                    },
                    "2": {
                        "Value": "src/tests/Utilities/Arbitrary_Input_Merger/arbitrary_input_merger_test_data/base_input.md",
                    },
                },
            },
        },
        {
            "input": {
                "file_path": "src/tests/Utilities/Arbitrary_Input_Merger/arbitrary_input_merger_test_data/unsorted_priorities.md"
            },
            "expected": {
                "Process": {
                    "Temperature": {
                        "Value": 320,
                        "Unit": "K",
                    },
                    "Pressure": {
                        "Value": 5,
                        "Unit": "pa",
                    },
                    "Owner": {
                        "Value": "LayerOne",
                        "Unit": "-",
                    },
                },
                "Economics": {
                    "CapEx": {
                        "Value": 120,
                    },
                    "OpEx": {
                        "Value": 50,
                    },
                },
                "Input files to merge": {
                    "10": {
                        "Value": "src/tests/Utilities/Arbitrary_Input_Merger/arbitrary_input_merger_test_data/base_input.md",
                    },
                    "2": {
                        "Value": "src/tests/Utilities/Arbitrary_Input_Merger/arbitrary_input_merger_test_data/override_one.md",
                    },
                },
            },
        },
        {
            "input": {
                "file_path": "src/tests/Utilities/Arbitrary_Input_Merger/arbitrary_input_merger_test_data/missing_reference.md"
            },
            "expected": {
                "Error": FileNotFoundError,
            },
        },
        {
            "input": {
                "file_path": "src/tests/Utilities/Arbitrary_Input_Merger/arbitrary_input_merger_test_data/invalid_priority.md"
            },
            "expected": {
                "Error": ValueError,
            },
        },
    ],
    ids=[
        "with_base_file",
        "unsorted_priorities",
        "missing_reference",
        "invalid_priority",
    ],
)
def test_arbitrary_input_merger(case, request):
    """
    Tests input merger functionality:

    "with_base_file"
        - Input contains a Base input file table
        - Multiple files are merged by priority (lowest number = highest priority)
        - Full Process + Economics structure is expected

    "unsorted_priorities"
        - Priorities are listed out of order (10 before 2)
        - Files are merged by numeric priority, not by listed or string order

    "missing_reference"
        - Input references a Base input file that is missing

    "invalid_priority"
        - Priority is not an integer (a name, as used before numbered priorities)
    """

    input_data = case["input"]
    expected_data = case["expected"]

    file_path = input_data["file_path"]

    # Get pytest case identifier (used for branching logic)
    test_id = request.node.callspec.id

    # Error cases: a missing reference raises FileNotFoundError,
    # a priority that is not an integer raises ValueError
    if test_id in ("missing_reference", "invalid_priority"):
        with pytest.raises(expected_data["Error"]):
            convert_input_to_dictionary(file_path)
        return

    # Run conversion on the selected input file
    merged_result = convert_input_to_dictionary(file_path)

    # Merge cases: full Process + Economics structure
    check_dicts(merged_result, expected_data)