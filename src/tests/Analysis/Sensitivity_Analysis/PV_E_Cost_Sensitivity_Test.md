# Input files to merge

Name | Value
--- | ---
PV-E Base Model | src/tests/e2e_lca/data/PV_E/PV_E_TEA_LCA.md
Default TEA + LCA | pyH2A.Config~Defaults_TEA_LCA.md

# Dependent variable

Name | Path to variable | Variable unit | Comment
--- | --- | --- | ---
Levelized cost | Dependent Variables > Levelized cost > Value | USD/kg[H2] | Levelized cost of hydrogen

# Sensitivity_Analysis

Name | Value | Comment
--- | --- | ---
Output File | src/tests/Analysis/Sensitivity_Analysis/Cost_Sensitivity_Output.txt | Text file with sensitivity analysis results

# Parameters - Sensitivity_Analysis

Name | Parameter path | Type | Values 
--- | --- | --- | --- 
Stack repl. cost (% of E-CAPEX) | Planned Replacement > Electrolyzer stack replacement > Cost_Value | value | 20%; 80%
PV CAPEX (USD/kW) | Direct Capital Costs - PV > PV CAPEX > Value | value | 400; 1600
Electrolyzer CAPEX (USD/kW) | Direct Capital Costs - Electrolyzer > Electrolyzer CAPEX > Value | value | 400; 1600
Electrolyzer efficiency (kg H_{2}/kWh) | Electrolyzer > Hydrogen yield per unit energy > Value | value | 0.015; 0.025
PV power loss per year | Photovoltaic > Power loss per year > Value | value | 0.25%; 1.0%
Electrolyzer power increase per year | Electrolyzer > Power requirement increase per year > Value | value | 0.15%; 0.6%

# Methods - Sensitivity_Analysis

Name | Method Name | Arguments
--- | --- | ---
Sensitivity box plot | sensitivity_box_plot | {'show': False, 'save': True, 'pdf': False, 'fig_width': 8, 'label_offset': 0.06, 'lim_extra': 0.25, 'fig_height': 5.4, 'bottom': 0.1, 'top': 0.98, 'format_cutoff': 7}