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
Samples | 100 | Not used, since the results are read from the input file.
Input File | src/tests/Analysis/Monte_Carlo/Monte_Carlo_Output.npz | Written by PV_E_Monte_Carlo_Test.md

# Parameters - Monte_Carlo_Analysis

Name | Parameter path | Type | Values | Comment
--- | --- | --- | --- | ---
Reverse osmosis recovery rate / - | Reverse Osmosis > Recovery rate > Value | value | Base; 80% | Rows are in reversed order compared to PV_E_Monte_Carlo_Test.md
Electrolyzer efficiency / kg[H2]/kWh[electricity] | Electrolyzer > Hydrogen yield per unit energy > Value | value | Base; 0.022 |
Battery energy density / kWh/kg[battery] | Battery > Energy density > Value | value | Base; 0.25 |
Solar module efficiency / - | Photovoltaic > Efficiency > Value | value | Base; 0.3 | Named "PV efficiency / -" in PV_E_Monte_Carlo_Test.md
