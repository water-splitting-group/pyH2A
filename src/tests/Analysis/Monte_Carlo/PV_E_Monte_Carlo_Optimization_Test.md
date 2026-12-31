# Input files to merge

Name | Value
--- | ---
PV-E Base Model | src/tests/e2e_lca/data/PV_E/PV_E_TEA_LCA.md
Default TEA + LCA | pyH2A.Config~Defaults_TEA_LCA.md

# Dependent variable

Name | Path to variable | Variable unit | Target range
--- | --- | --- | ---
Global warming potential (GWP100) | Dependent Variables > Climate change: fossil - Global warming potential (GWP100) > Value | kg[$CO_{2}$-Eq]/kg[H2] | 1.0; 1.2

# Monte_Carlo_Analysis

Name | Value | Comment
--- | --- | ---
Samples | 8 | Kept small to limit the run time of the test
Random seed | 2026 | Seed for reproducible sampling of the parameter values
Optimize at every point | True | PV power and battery capacity are optimized for every sample
Output File | src/tests/Analysis/Monte_Carlo/Monte_Carlo_Optimization_Output.npz

# Parameters - Monte_Carlo_Analysis

Name | Parameter path | Type | Values
--- | --- | --- | ---
PV efficiency / - | Photovoltaic > Efficiency > Value | value | Base; 0.3
Battery energy density / kWh/kg[battery] | Battery > Energy density > Value | value | Base; 0.25
Electrolyzer efficiency / kg[H2]/kWh[electricity] | Electrolyzer > Hydrogen yield per unit energy > Value | value | Base; 0.022

# Methods - Monte_Carlo_Analysis

Name | Method Name | Arguments
--- | --- | ---
Colored scatter | plot_colored_scatter | {'save': True, 'pdf': False, 'grid_points': 2, 'show': False}

# Optimization_Analysis

Name | Value | Comment
--- | --- | ---
Direction | minimize | Minimizing the dependent variable
Population size | 5 | Kept small to limit the run time of the test
Maximum iterations | 10 | Not sufficient for one of the samples
Random seed | 2026 | Seed for reproducible results

# Parameters - Optimization_Analysis

Name | Parameter path | Values
--- | --- | ---
Photovoltaic nominal power / MW | Photovoltaic > Nominal power > Value | 500 ; 3000
Battery design capacity / MWh | Battery > Design capacity > Value | 300 ; 4000
