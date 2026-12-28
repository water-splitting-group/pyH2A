# Input files to merge

Name | Value
--- | ---
PV-E Base Model | src/tests/end_to_end/PV_E_Base_test.md
Default TEA | pyH2A.Config~Defaults_TEA.md

# Comparative_MC_Analysis

Name | Value | Image
--- | --- | ---
PV + E | src/tests/Analysis/Comparative_MC/PV_E_Monte_Carlo.md | pyH2A.Other~PV_E_Clipart.png
PV + E + Battery | src/tests/Analysis/Comparative_MC/PV_E_Battery_Monte_Carlo.md |

# Methods - Comparative_MC_Analysis

Name | Method Name | Arguments
--- | --- | ---
Distance histogram | plot_comparative_distance_histogram | {'save': True, 'pdf': False, 'show': False, 'fig_height': 4}
Distance response relationship | plot_comparative_distance_response_relationship | {'save': True, 'pdf': False, 'show': False, 'table_kwargs': {'height': 0.3, 'colWidths': [0.65, 0.25, 0.07, 0.25]}}
Combined distance | plot_combined_distance | {'save': True, 'pdf': False, 'show': False, 'left': 0.06, 'right': 0.64, 'fig_width': 13, 'table_kwargs': {'colWidths': [0.75, 0.25, 0.1, 0.25]}}
