# Input files to merge

Name | Value
--- | ---
PV-E Base Model | src/tests/end_to_end/PV_E_Base_test.md
Default TEA | pyH2A.Config~Defaults_TEA.md

# Other Variable Operating Cost - Cleaning

Name | Value | Unit
--- | --- | ---
Panel cleaning | 1000 | USD
Cleaning supplies | 500 | USD

# Other Variable Operating Cost - Monitoring

Name | Value | Unit
--- | --- | ---
Data service | 200 | USD

# Grid Electricity

Name | Value | Unit
--- | --- | ---
Cost | 0 | USD/kWh

# Contribution_Analysis

# Methods - Contribution_Analysis

Name | Method Name | Arguments
--- | --- | ---
Other variable operating costs | contribution_plot | {'path': 'Other Variable Operating Cost > Contributions > Value', 'name': 'Variable_Costs', 'save': True, 'pdf': False}
