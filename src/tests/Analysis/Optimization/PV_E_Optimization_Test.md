# Input files to merge

Name | Value
--- | ---
PV-E Base Model | src/tests/e2e_lca/data/PV_E/PV_E_TEA_LCA.md
Default TEA + LCA | pyH2A.Config~Defaults_TEA_LCA.md

# Dependent variable

Name | Path to variable | Variable unit | Comment
--- | --- | --- | ---
Global warming potential (GWP100) | Dependent Variables > Climate change: fossil - Global warming potential (GWP100) > Value | kg[$CO_{2}$-Eq]/kg[H2] | Climate change impact per kg of hydrogen

# Optimization_Analysis

Name | Value | Comment
--- | --- | ---
Direction | minimize | Minimizing the dependent variable
Population size | 3 | Kept small to limit the run time of the test
Random seed | 2026 | Seed for reproducible results
Output File | src/tests/Analysis/Optimization/Optimization_Output.txt | Text file with optimization result

# Parameters - Optimization_Analysis

Name | Parameter path | Values | Comment
--- | --- | --- | --- 
Electrolyzer nominal power / MW | Electrolyzer > Nominal power > Value | 100 ; 1000 | Sizing of electrolyzer
Photovoltaic nominal power / MW | Photovoltaic > Nominal power > Value | 500 ; 3000 | Sizing of PV system
Battery design capacity / MWh | Battery > Design capacity > Value | 300 ; 4000 | Sizing of battery
