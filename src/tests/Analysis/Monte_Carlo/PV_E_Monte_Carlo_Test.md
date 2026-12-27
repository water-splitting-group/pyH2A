# Input files to merge

Name | Value
--- | ---
PV-E Base Model | src/tests/e2e_lca/data/PV_E/PV_E_TEA_LCA.md
Default TEA + LCA | pyH2A.Config~Defaults_TEA_LCA.md

# Dependent variable

Name | Path to variable | Variable unit | Target range | Comment
--- | --- | --- | --- | ---
Global warming potential (GWP100) | Dependent Variables > Climate change: fossil - Global warming potential (GWP100) > Value | kg[$CO_{2}$-Eq]/kg[H2] | 1.5; 1.6 | Target range provided in same units as dependent variable (kg[$CO_{2}$]/kg[H2])

# Monte_Carlo_Analysis

Name | Value | Comment
--- | --- | ---
Samples | 100 | Number of samples in Monte Carlo simulation.
Random seed | 2026 | Seed for reproducible sampling of the parameter values.
Output File | src/tests/Analysis/Monte_Carlo/Monte_Carlo_Output.npz

# Parameters - Monte_Carlo_Analysis

Name | Parameter path | Type | Values | Comment
--- | --- | --- | --- | --- 
PV efficiency / - | Photovoltaic > Efficiency > Value | value | Base; 30% | Efficiency of PV panels, affects required amount of solar panels
Battery energy density / kWh/kg[battery] | Battery > Energy density > Value | value | Base; 0.25 | Energy density of batteries in kWh/kg[battery]
Electrolyzer efficiency / kg[H2]/kWh[electricity] | Electrolyzer > Hydrogen yield per unit energy > Value | value | Base; 0.022 | Efficiency of electrolyzer for the conversion of electricity to hydrogen
Reverse osmosis recovery rate / - | Reverse Osmosis > Recovery rate > Value | value | Base; 80% | Recovery rate for purified water from seawater for reverse osmosis 

# Methods - Monte_Carlo_Analysis

Name | Method Name | Arguments
--- | --- | ---
Colored scatter | plot_colored_scatter | {'save': True, 'pdf': False, 'grid_points': 5, 'show': False}
Colored scatter 3D | plot_colored_scatter_3D | {'save': True, 'pdf': False}
Distance histogram | plot_distance_histogram | {'save': True, 'pdf': False, 'show': False, 'fig_width': 12, 'left': 0.05, 'right': 0.4, 'table_kwargs': {'colWidths': [1.0, 0.25, 0.07, 0.25]}}
Distance cost relationship | plot_distance_response_relationship | {'save': True, 'pdf': False, 'show': False}
