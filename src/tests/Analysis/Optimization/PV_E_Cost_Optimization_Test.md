# Input files to merge

Name | Value
--- | ---
PV-E Base Model | src/tests/end_to_end/PV_E_Base_test.md
Default TEA | pyH2A.Config~Defaults_TEA.md

# Battery

Name | Value | Unit | Comment
--- | --- | --- | ---
Design capacity | 0.0001 | MWh | Setting battery to very small capacity

# Dependent variable

Name | Path to variable | Variable unit | Comment
--- | --- | --- | ---
Levelized cost | Dependent Variables > Levelized cost > Value | USD/kg[H2] | Levelized cost of hydrogen

# Optimization_Analysis

Name | Value | Comment
--- | --- | ---
Direction | minimize | Minimizing the dependent variable
Population size | 10 | Kept small to limit the run time of the test
Convergence tolerance | 1e-6 | The default (0.01) stops too early for the precision checked by the test
Random seed | 2026 | Seed for reproducible results
Output File | src/tests/Analysis/Optimization/Cost_Optimization_Output.txt | Text file with optimization result

# Parameters - Optimization_Analysis

Name | Parameter path | Values | Comment
--- | --- | --- | --- 
Photovoltaic nominal power ratio to electrolyzer / - | Photovoltaic > Nominal power > Value | 0.3 ; 20 | Sizing of PV system relative to electrolyzer