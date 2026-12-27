# Input files to merge

Name | Value
--- | ---
PV-E Base Model | src/tests/e2e_lca/data/PV_E/PV_E_TEA_LCA.md
Default TEA + LCA | pyH2A.Config~Defaults_TEA_LCA.md

# Dependent variable

Name | Path to variable | Variable unit | Target range
--- | --- | --- | ---
Levelized cost | Dependent Variables > Levelized cost > Value | USD/kg[H2] | 2.0; 3.3

# Monte_Carlo_Analysis

Name | Value | Comment
--- | --- | ---
Samples | 4 | Fewer samples than required for smoothing
Random seed | 2026 | Seed for reproducible sampling of the parameter values

# Parameters - Monte_Carlo_Analysis

Name | Parameter path | Type | Values
--- | --- | --- | ---
PV CAPEX (USD/kW) | Direct Capital Costs - PV > PV CAPEX > Value | value | Base; 400
Electrolyzer CAPEX (USD/kW) | Direct Capital Costs - Electrolyzer > Electrolyzer CAPEX > Value | value | Base; 400
PV power loss per year | Photovoltaic > Power loss per year > Value | factor | 1; 0.5
